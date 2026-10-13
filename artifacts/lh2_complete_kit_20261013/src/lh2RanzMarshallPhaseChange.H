#ifndef lh2RanzMarshallPhaseChange_H
#define lh2RanzMarshallPhaseChange_H

#include "singleComponentPhaseChange.H"
#include "LH2SaturationTable.H"
#include <memory>

namespace Foam
{
namespace fv
{

// Thermal mass-transfer closure for the liquid/vapour interface.
// It reuses Foundation 12's singleComponentPhaseChange source accounting
// (phase continuity, energy/latent heat) and supplies a saturation-table
// dependent Ranz-Marshall rate.
class lh2RanzMarshallPhaseChange
:
    public singleComponentPhaseChange
{
    scalar Cevap_;
    scalar Ccond_;
    scalar dInterface_;
    scalar Nu_;
    scalar Tcrit_;
    scalar pCrit_;
    lh2::SaturationState coolPropAtPressure(const scalar p) const;

    mutable autoPtr<volScalarField> mDotEvapField_;
    mutable autoPtr<volScalarField> mDotCondField_;
    mutable autoPtr<volScalarField> qEvapField_;
    mutable autoPtr<volScalarField> qCondField_;
    mutable autoPtr<volScalarField> rhohField_;
    mutable autoPtr<volScalarField> alphaViolationField_;

    void readCoeffs();
    void checkSubcriticalInterface
    (
        const label celli,
        const scalar interfaceArea,
        const scalar pCell,
        const scalar Tliquid,
        const scalar Tvapour,
        const scalar alphaLiquid
    ) const;

public:
    TypeName("lh2RanzMarshallPhaseChange");

    lh2RanzMarshallPhaseChange
    (
        const word& name,
        const word& modelType,
        const fvMesh& mesh,
        const dictionary& dict
    );

    virtual tmp<DimensionedField<scalar, volMesh>> mDot() const override;
    virtual tmp<DimensionedField<scalar, volMesh>> Tchange() const override;
    virtual bool read(const dictionary& dict) override;
};

}
}

#endif
