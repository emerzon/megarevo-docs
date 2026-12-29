"""One firmware version: the DSP file, and optionally the ARM file that belongs to it."""

from .c28x.program import Program
from .dsp import Dsp


class Firmware:
    """``fw.dsp`` runs routines of the DSP, ``fw.arm`` those of the ARM.

    ``module`` is a Ghidra module that ``c28x.pcode.prepare_module`` has prepared. With it, the
    DSP code runs on that module's description of the processor, not on this project's own.
    """

    def __init__(self, dsp, arm=None, module=None):
        program = Program(dsp)
        if module:
            from .c28x.pcode import PcodeCpu
            machine = PcodeCpu(program, module)
        else:
            from .c28x.cpu import Cpu
            machine = Cpu(program)
        self.dsp, self.arm = Dsp(machine), None
        if arm:
            from .arm import Arm
            self.arm = Arm(arm)
