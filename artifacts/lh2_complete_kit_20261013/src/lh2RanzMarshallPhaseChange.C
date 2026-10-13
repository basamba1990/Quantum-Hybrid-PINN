#include "lh2RanzMarshallPhaseChange.H"
#include "basicThermo.H"
#include "fvcGrad.H"
#include "addToRunTimeSelectionTable.H"
#include "IOstreams.H"
#include "fileName.H"
#define EXTERNC
#include "CoolProp/CoolPropLib.h"
#include <algorithm>
#include <stdexcept>
#include <string>

namespace Foam
{
namespace fv
{
    defineTypeNameAndDebug(lh2RanzMarshallPhaseChange, 0);
    addToRunTimeSelectionTable
    (
        fvModel,
        lh2RanzMarshallPhaseChange,
        dictionary
    );
}
}

void Foam::fv::lh2RanzMarshallPhaseChange::readCoeffs()
{
    Cevap_ = coeffs().lookupOrDefault<scalar>("Cevap", 1.0);
    Ccond_ = coeffs().lookupOrDefault<scalar>("Ccond", 1.0);
    dInterface_ = coeffs().lookupOrDefault<scalar>("dInterface", 5e-4);
    Nu_ = coeffs().lookupOrDefault<scalar>("Nu", 2.0);
    Tcrit_ = coeffs().lookupOrDefault<scalar>("Tcrit", 33.1443326883113);
    pCrit_ = coeffs().lookupOrDefault<scalar>("pCrit", 1296357.6060553084);

    if (Cevap_ < 0 || Ccond_ < 0 || dInterface_ <= 0 || Nu_ <= 0)
    {
        FatalErrorInFunction
            << "Cevap/Ccond must be non-negative; dInterface and Nu must be positive"
            << exit(FatalError);
    }
    if (Tcrit_ <= 0 || pCrit_ <= 0)
    {
        FatalErrorInFunction
            << "Tcrit and pCrit must be positive"
            << exit(FatalError);
    }
}

void Foam::fv::lh2RanzMarshallPhaseChange::checkSubcriticalInterface
(
    const label celli,
    const scalar interfaceArea,
    const scalar pCell,
    const scalar Tliquid,
    const scalar Tvapour,
    const scalar alphaLiquid
) const
{
    if
    (
        interfaceArea > SMALL
     && (pCell >= pCrit_ || Tliquid >= Tcrit_ || Tvapour >= Tcrit_)
    )
    {
        FatalErrorInFunction
            << "Refusing to evaluate the subcritical LH2 saturation/phase-change "
            << "closure outside its domain in interface cell " << celli << nl
            << "alpha.liquid=" << alphaLiquid << " p=" << pCell
            << " Pa, T.liquid=" << Tliquid << " K, T.vapour=" << Tvapour
            << " K; limits are p<pCrit=" << pCrit_ << " Pa and T<Tcrit="
            << Tcrit_ << " K. No clipping or zero-source substitution was applied. "
            << "A validated single-phase EOS and coherent phase-state transition "
            << "are required to continue beyond these limits."
            << exit(FatalError);
    }
}

Foam::fv::lh2RanzMarshallPhaseChange::lh2RanzMarshallPhaseChange
(
    const word& name,
    const word& modelType,
    const fvMesh& mesh,
    const dictionary& dict
)
:
    singleComponentPhaseChange
    (
        name,
        modelType,
        mesh,
        dict,
        {false, false},
        {false, false}
    ),
    Cevap_(1.0),
    Ccond_(1.0),
    dInterface_(5e-4),
    Nu_(2.0),
    Tcrit_(33.1443326883113),
    pCrit_(1296357.6060553084)
{
    readCoeffs();

    Info<< "Using CoolProp HEOS ParaHydrogen saturation properties directly" << nl
        << "Ranz-Marshall closure: Cevap=" << Cevap_
        << ", Ccond=" << Ccond_
        << ", dInterface=" << dInterface_ << " m, Nu=" << Nu_
        << ", Tcrit=" << Tcrit_ << " K, pCrit=" << pCrit_ << " Pa" << endl;

    const word instance(mesh.time().name());
    mDotEvapField_.reset
    (
        new volScalarField
        (
            IOobject("mDotEvap", instance, mesh, IOobject::READ_IF_PRESENT, IOobject::AUTO_WRITE),
            mesh, dimensionedScalar("zero", dimDensity/dimTime, Zero)
        )
    );
    mDotCondField_.reset
    (
        new volScalarField
        (
            IOobject("mDotCond", instance, mesh, IOobject::READ_IF_PRESENT, IOobject::AUTO_WRITE),
            mesh, dimensionedScalar("zero", dimDensity/dimTime, Zero)
        )
    );
    qEvapField_.reset
    (
        new volScalarField
        (
            IOobject("qEvap", instance, mesh, IOobject::READ_IF_PRESENT, IOobject::AUTO_WRITE),
            mesh,
            dimensionedScalar("zero", dimDensity/dimTime*dimEnergy/dimMass, Zero)
        )
    );
    qCondField_.reset
    (
        new volScalarField
        (
            IOobject("qCond", instance, mesh, IOobject::READ_IF_PRESENT, IOobject::AUTO_WRITE),
            mesh,
            dimensionedScalar("zero", dimDensity/dimTime*dimEnergy/dimMass, Zero)
        )
    );
    rhohField_.reset
    (
        new volScalarField
        (
            IOobject("rhoh", instance, mesh, IOobject::READ_IF_PRESENT, IOobject::AUTO_WRITE),
            mesh, dimensionedScalar("zero", dimDensity*dimEnergy/dimMass, Zero)
        )
    );
    alphaViolationField_.reset
    (
        new volScalarField
        (
            IOobject("alphaViolation", instance, mesh, IOobject::READ_IF_PRESENT, IOobject::AUTO_WRITE),
            mesh, dimensionedScalar("zero", dimless, Zero)
        )
    );
}

lh2::SaturationState Foam::fv::lh2RanzMarshallPhaseChange::coolPropAtPressure(const scalar p) const
{
    if (p <= 0 || p >= pCrit_)
    {
        FatalErrorInFunction << "ParaHydrogen saturation query outside subcritical pressure: " << p
            << " Pa; pCrit=" << pCrit_ << exit(FatalError);
    }
    auto prop = [p](const char* output, const double quality)
    {
        const double value = PropsSI(output, "P", static_cast<double>(p), "Q", quality, "ParaHydrogen");
        if (!std::isfinite(value))
        {
            FatalErrorInFunction << "CoolProp returned non-finite " << output
                << " at p=" << p << " Pa" << exit(FatalError);
        }
        return value;
    };
    lh2::SaturationState s{};
    s.p = p;
    s.T = prop("T", 0.0);
    s.hLiquid = prop("H", 0.0);
    s.hVapour = prop("H", 1.0);
    s.hfg = s.hVapour - s.hLiquid;
    s.rhoLiquid = prop("D", 0.0);
    s.rhoVapour = prop("D", 1.0);
    s.cpLiquid = prop("C", 0.0);
    s.cpVapour = prop("C", 1.0);
    s.muLiquid = prop("V", 0.0);
    s.muVapour = prop("V", 1.0);
    s.kLiquid = prop("L", 0.0);
    s.kVapour = prop("L", 1.0);
    if (!(s.hfg > 0 && s.rhoLiquid > 0 && s.rhoVapour > 0))
    {
        FatalErrorInFunction << "Invalid CoolProp ParaHydrogen saturation state at p=" << p
            << " Pa" << exit(FatalError);
    }
    return s;
}

Foam::tmp<Foam::DimensionedField<Foam::scalar, Foam::volMesh>>
Foam::fv::lh2RanzMarshallPhaseChange::mDot() const
{
    const volScalarField& alphaL =
        mesh().lookupObject<volScalarField>(alphaNames().first());
    const volScalarField& alphaV =
        mesh().lookupObject<volScalarField>(alphaNames().second());
    const volScalarField& TL = thermos().first().T();
    const volScalarField& TV = thermos().second().T();
    const volScalarField& pField = p();
    const volScalarField& kL = thermos().first().kappa();
    const volScalarField& kV = thermos().second().kappa();
    const volVectorField gradAlpha(fvc::grad(alphaL));

    tmp<volScalarField::Internal> tRate
    (
        volScalarField::Internal::New
        (
            "mDot.lh2RanzMarshall",
            mesh(),
            dimensionedScalar("zero", dimDensity/dimTime, Zero)
        )
    );
    volScalarField::Internal& rate = tRate.ref();
    const scalar dt = max(mesh().time().deltaTValue(), SMALL);
    const volScalarField& heL = thermos().first().he();
    const volScalarField& heV = thermos().second().he();
    tmp<volScalarField::Internal> tRhoL(rho(0));
    tmp<volScalarField::Internal> tRhoV(rho(1));
    const volScalarField::Internal& rhoL = tRhoL();
    const volScalarField::Internal& rhoV = tRhoV();
    scalarField& mDotEvap = mDotEvapField_().primitiveFieldRef();
    scalarField& mDotCond = mDotCondField_().primitiveFieldRef();
    scalarField& qEvap = qEvapField_().primitiveFieldRef();
    scalarField& qCond = qCondField_().primitiveFieldRef();
    scalarField& rhoh = rhohField_().primitiveFieldRef();
    scalarField& alphaViolation = alphaViolationField_().primitiveFieldRef();

    forAll(rate, celli)
    {
        const scalar ai = mag(gradAlpha.internalField()[celli]);
        checkSubcriticalInterface
        (
            celli,
            ai,
            pField.internalField()[celli],
            TL.internalField()[celli],
            TV.internalField()[celli],
            alphaL.internalField()[celli]
        );

        const lh2::SaturationState sat = coolPropAtPressure(pField.internalField()[celli]);

        const scalar superheatL = max(TL.internalField()[celli] - sat.T, scalar(0));
        const scalar subcoolV = max(sat.T - TV.internalField()[celli], scalar(0));

        scalar evaporation =
            Cevap_*Nu_*kL.internalField()[celli]*ai*superheatL
           /(dInterface_*sat.hfg);
        scalar condensation =
            Ccond_*Nu_*kV.internalField()[celli]*ai*subcoolV
           /(dInterface_*sat.hfg);

        // Bound the explicit phase-change rate by the donor mass present in
        // this cell over one time-step. The inherited Foundation model then
        // applies the corresponding implicit phase and energy sources.
        evaporation = min
        (
            evaporation,
            max(alphaL.internalField()[celli], scalar(0))*sat.rhoLiquid/dt
        );
        condensation = min
        (
            condensation,
            max(alphaV.internalField()[celli], scalar(0))*sat.rhoVapour/dt
        );
        rate[celli] = evaporation - condensation;
        mDotEvap[celli] = evaporation;
        mDotCond[celli] = condensation;
        qEvap[celli] = evaporation*sat.hfg;
        qCond[celli] = condensation*sat.hfg;
        rhoh[celli] =
            alphaL.internalField()[celli]*rhoL[celli]*heL.internalField()[celli]
          + alphaV.internalField()[celli]*rhoV[celli]*heV.internalField()[celli];
        const scalar alphaValue = alphaL.internalField()[celli];
        alphaViolation[celli] =
            max(-alphaValue, scalar(0)) + max(alphaValue - scalar(1), scalar(0));
    }

    mDotEvapField_().correctBoundaryConditions();
    mDotCondField_().correctBoundaryConditions();
    qEvapField_().correctBoundaryConditions();
    qCondField_().correctBoundaryConditions();
    rhohField_().correctBoundaryConditions();
    alphaViolationField_().correctBoundaryConditions();
    return tRate;
}

Foam::tmp<Foam::DimensionedField<Foam::scalar, Foam::volMesh>>
Foam::fv::lh2RanzMarshallPhaseChange::Tchange() const
{
    const volScalarField& pField = p();
    const volScalarField& alphaL =
        mesh().lookupObject<volScalarField>(alphaNames().first());
    const volScalarField& TL = thermos().first().T();
    const volScalarField& TV = thermos().second().T();
    const volVectorField gradAlpha(fvc::grad(alphaL));
    tmp<volScalarField::Internal> tTchange
    (
        volScalarField::Internal::New
        (
            "Tchange.lh2Saturation",
            mesh(),
            dimensionedScalar("zero", dimTemperature, Zero)
        )
    );
    volScalarField::Internal& TchangeField = tTchange.ref();

    forAll(TchangeField, celli)
    {
        checkSubcriticalInterface
        (
            celli,
            mag(gradAlpha.internalField()[celli]),
            pField.internalField()[celli],
            TL.internalField()[celli],
            TV.internalField()[celli],
            alphaL.internalField()[celli]
        );
        try
        {
            TchangeField[celli] = coolPropAtPressure(pField.internalField()[celli]).T;
        }
        catch (const std::exception& e)
        {
            FatalErrorInFunction
                << "EOS table lookup failed in Tchange at cell " << celli
                << ", p=" << pField.internalField()[celli] << " Pa: " << e.what()
                << exit(FatalError);
        }
    }
    return tTchange;
}

bool Foam::fv::lh2RanzMarshallPhaseChange::read(const dictionary& dict)
{
    if (singleComponentPhaseChange::read(dict))
    {
        readCoeffs();
        return true;
    }
    return false;
}
