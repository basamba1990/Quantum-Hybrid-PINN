#!/usr/bin/env bash
set -euo pipefail
CASE=${1:?usage: $0 /absolute/path/to/case}
LOG=${2:-$CASE/solver_100s.log}
export FOAM_INST_DIR=/opt
export WM_PROJECT=OpenFOAM
export WM_PROJECT_VERSION=12
export WM_PROJECT_DIR=/opt/openfoam12
export WM_PROJECT_USER_DIR=${WM_PROJECT_USER_DIR:-$HOME/OpenFOAM/root-12}
export WM_ARCH_OPTION=64 WM_PRECISION_OPTION=DP WM_LABEL_SIZE=32
export WM_COMPILER_TYPE=system WM_COMPILER=Gcc WM_COMPILE_OPTION=Opt WM_MPLIB=SYSTEMOPENMPI
source "$WM_PROJECT_DIR/etc/config.sh/functions"
source "$WM_PROJECT_DIR/etc/config.sh/settings"
export PATH="$WM_PROJECT_DIR/platforms/linuxArm64GccDPInt32Opt/bin:$PATH"
export LD_LIBRARY_PATH="$WM_PROJECT_DIR/platforms/linuxArm64GccDPInt32Opt/lib:$WM_PROJECT_DIR/platforms/linuxArm64GccDPInt32Opt/lib/openmpi-system:/opt/coolprop/lib:${LD_LIBRARY_PATH:-}"
mkdir -p "$(dirname "$LOG")"
cd "$CASE"
nohup foamMultiRun -libs '("liblh2RanzMarshallPhaseChange.so" "liblh2ReducedCHTFoam.so")' >> "$LOG" 2>&1 < /dev/null &
echo "PID=$!"
echo "CASE=$CASE"
echo "LOG=$LOG"
