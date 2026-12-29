"""Decoder for the TI C28x instruction set, with FPU32 and TMU.

``decode(mem, pc)`` returns ``(length_in_words, operation, operands)``. ``mem`` is any
sequence of 16-bit words, indexed by word address.

Operation names are internal. They follow TI's mnemonics, with a suffix where one mnemonic
covers several forms: ``MOVL_M_ACC`` is ``MOVL loc32,ACC``, and ``ADDB_AX`` is ``ADDB AX,#8bit``.

Operands are tuples:

=============  ==========================================================
``('l16', b)``  a 16-bit location, given by its addressing-mode byte
``('l32', b)``  a 32-bit location, given by its addressing-mode byte
``('r', n)``    a register, by name
``('i', v)``    an integer
``('f', v)``    a 32-bit float, as its bit pattern
``('a', v)``    a program address
``('cc', n)``   a condition, by name
=============  ==========================================================

An operation called ``??`` is one this decoder does not know.
"""

# Condition codes of the integer core and of the FPU
CC = ['NEQ','EQ','GT','GEQ','LT','LEQ','HI','HIS','LO','LOS','NOV','OV','NTC','TC','NBIO','UNC']
CF = ['NEQ','EQ','GT','GEQ','LT','LEQ','r6','r7','r8','r9','TF','NTF','LU','LV','UNC','UNCF']


def s8(v): return v-256 if v & 0x80 else v
def s16(v): return v-65536 if v & 0x8000 else v
def l16(b): return ('l16', b & 0xFF)
def l32(b): return ('l32', b & 0xFF)
def r(n): return ('r', n)
def i(v): return ('i', v)
def AX(b): return ('r', 'AH' if b & 1 else 'AL')
def R(n): return ('r', 'R%d' % (n & 7))
def XAR(n): return ('r', 'XAR%d' % (n & 7))
def AR(n): return ('r', 'AR%d' % (n & 7))
def f16(hi): return ('f', (hi & 0xFFFF) << 16)

# Operations whose first byte is 0x76, 0x56 (two and one word), 0xE2 and 0xE6
X76 = {0x00:'POP_ST1',0x01:'POP_DPST1',0x02:'IRET',0x03:'POP_DP',0x04:'LC_XAR7',0x08:'PUSH_ST1',0x09:'PUSH_DPST1',0x0A:'PUSH_IFR',0x0B:'PUSH_DP',
       0x11:'POP_P',0x12:'POP_DBGIER',0x13:'POP_ST0',0x14:'LRET',0x15:'POP_TST0',0x16:'INTR_NMI',0x17:'NASP',0x18:'PUSH_ST0',0x19:'PUSH_TST0',0x1A:'EDIS',0x1B:'ASP',
       0x1C:'INTR_EMU',0x1D:'PUSH_P',0x0E:'PUSH_DBGIER',0x20:'LB_XAR7',0x21:'IDLE',0x22:'EALLOW',0x24:'ESTOP1',0x25:'ESTOP0'}
X56_2 = {0x01:('ADDL_M','l32','ACC'),0x02:('MOV_OVC','l16',None),0x05:('IMPYL_P','l32',None),0x06:('MOV_ACC_T','l16',None),
         0x11:('SQRS','l16',None),0x13:('ZALR','l16',None),0x15:('SQRA','l16',None),0x17:('SUBCUL','l32',None),0x21:('MOVX_TL','l16',None),
         0x23:('ADD_ACC_T','l16',None),0x25:('TBIT_T','l16',None),0x27:('SUB_ACC_T','l16',None),0x28:('MOVU_M_OVC','l16',None),0x29:('MOV_M_OVC','l16',None),
         0x3C:('XPREAD_AL','l16',None),0x3D:('XPWRITE_AL','l16',None),0x40:('ADDCL','l32',None),0x41:('SUBL_M','l32','ACC'),0x42:('QMPYXUL_P','l32',None),
         0x43:('IMPYSL_P','l32',None),0x44:('IMPYL_ACC','l32',None),0x45:('QMPYSL_P','l32',None),0x46:('QMPYAL_P','l32',None),0x47:('QMPYUL_P','l32',None),
         0x49:('SUBRL_M','l32','ACC'),0x4C:('IMPYAL_P','l32',None),0x50:('MINL','l32',None),0x51:('MAXCUL','l32',None),0x53:('ADDUL_ACC','l32',None),
         0x54:('SUBBL','l32',None),0x55:('SUBUL_ACC','l32',None),0x57:('ADDUL_P','l32',None),0x59:('MINCUL','l32',None),0x5D:('SUBUL_P','l32',None),
         0x61:('MAXL','l32',None),0x62:('MOVU_OVC','l16',None),0x63:('QMPYL_ACC','l32',None),0x65:('IMPYXUL_P','l32',None),0x67:('QMPYL_P','l32',None)}
X56_1 = {0x10:'ASRL_T',0x12:'SETC_CNF',0x14:'XB_AL',0x16:'CLRC_AMODE',0x18:'CMPR2',0x19:'CMPR1',0x1A:'SETC_M0M1MAP',0x1B:'CLRC_XF',0x1C:'CMPR3',0x1D:'CMPR0',
         0x1E:'SETC_AMODE',0x1F:'SETC_OBJMODE',0x20:'NORM_IND',0x22:'LSRL_T',0x24:'NORM_IND',0x26:'SETC_XF',0x2C:'ASR64_T',0x30:'NORM_IND',0x32:'NEGTC',0x33:'ZAPA',
         0x34:'XCALL_AL',0x35:'CSB',0x36:'CLRC_OBJMODE',0x38:'MOV_PM_AL',0x39:'MOV_PM_AH',0x3B:'LSLL_T',0x3E:'SAT64',0x52:'LSL64_T',0x56:'MOV_TL_0',0x58:'NEG64',
         0x5A:'NORM_IND',0x5B:'LSR64_T',0x5C:'CLRC_OVC',0x5E:'CMP64',0x5F:'ABSTC',0x77:'NORM_IND'}
E2R = {0x70:'MPY2PIF32',0x71:'DIV2PIF32',0x72:'IEXP2F32',0x73:'LOG2F32',0x77:'SQRTF32',0x78:'SINPUF32',0x79:'COSPUF32',0x7A:'ATANPUF32'}
E6R = {0x88:'F32TOI32',0x89:'I32TOF32',0x8A:'F32TOUI32',0x8B:'UI32TOF32',0x8D:'I16TOF32',0x8F:'UI16TOF32',0x92:'EISQRTF32',0x93:'EINVF32',0x94:'CMPF32',
       0x95:'ABSF32',0x96:'MAXF32',0x97:'MINF32',0xF1:'FRACF32'}

def decode(m, pc):
    """Decode the instruction at word address ``pc``."""
    w = m[pc]; h = w >> 8; b = w & 0xFF
    n = lambda: m[pc+1]
    a22 = lambda: ((b & 0x3F) << 16) | m[pc+1]
    rel = lambda: ('a', (pc + s16(m[pc+1])) & 0x3FFFFF)
    if h < 0x40:
        if h == 0:
            if b < 8: return 1, ('ITRAP0','ABORTI','POP_IFR','POP_AR1HAR0H','PUSH_RPC','PUSH_AR1HAR0H','LRETR','POP_RPC')[b], ()
            if b < 0x10: return 2, 'BANZ', (rel(), AR(b))
            if b < 0x20: return 1, 'INTR', (i(b & 15),)
            if b < 0x40: return 1, 'TRAP', (i(b & 31),)
            if b < 0x80: return 2, 'LB', (('a', a22()),)
            if b < 0xC0: return 2, 'LC', (('a', a22()),)
            return 2, 'FFC', (('a', a22()),)
        if h == 0x3E:
            t = b >> 4
            if t < 3: return 2, ('AND','OR','XOR')[t]+'_ACCI', (i(n()), i(b & 15))
            if 0x58 <= b < 0x60: return 1, 'MOV_XAR_PC', (XAR(b),)
            if 0x60 <= b < 0x68: return 1, 'LCR_XAR', (XAR(b),)
            if 0x30 <= b < 0x78: return 2, 'XBANZ/XCALL', (i(b), i(n()))
            return 1, '??', (i(w),)
        if w == 0x10AC: return 1, 'ADDL_ACC_P', ()
        if w == 0x11AC: return 1, 'SUBL_ACC_P', ()
        if w == 0x16AC: return 1, 'MOVL_ACC_P', ()
        T = {0x01:('SUBU_ACC',l16),0x03:('SUBL_ACC',l32),0x04:('SUB_ACC16',l16),0x05:('ADD_ACC16',l16),0x06:('MOVL_ACC',l32),0x07:('ADDL_ACC',l32),
             0x0A:('INC',l16),0x0B:('DEC',l16),0x0C:('ADDCU_ACC',l16),0x0D:('ADDU_ACC',l16),0x0E:('MOVU_ACC',l16),0x0F:('CMPL_ACC',l32),0x10:('MOVA_T',l16),
             0x11:('MOVS_T',l16),0x12:('MPY_ACC',l16),0x13:('MPYS_P',l16),0x16:('MOVP_T',l16),0x17:('MPYA_P',l16),0x1D:('SBBU_ACC',l16),0x1E:('MOVL_M_ACC',l32),
             0x1F:('SUBCU',l16),0x20:('MOV_M_IER',l16),0x21:('MOV_M_T',l16),0x22:('PUSH',l16),0x23:('MOV_IER',l16),0x24:('PREAD',l16),0x25:('MOV_ACC16',l16),
             0x26:('PWRITE',l16),0x27:('MOV_PL',l16),0x2A:('POP',l16),0x2B:('MOV_M_0',l16),0x2D:('MOV_T',l16),0x2F:('MOV_PH',l16),0x30:('MPYXU_ACC',l16),
             0x32:('MPYXU_P',l16),0x33:('MPY_P',l16),0x36:('MPYU_ACC',l16),0x37:('MPYU_P',l16),0x3F:('MOV_M_P',l16)}.get(h)
        if T: return 1, T[0], (T[1](b),)
        T = {0x08:'ADD_MI',0x14:'MAC_P',0x15:'MPYA_PI',0x18:'AND_MI',0x1A:'OR_MI',0x1B:'CMP_MI',0x1C:'XOR_MI',0x28:'MOV_MI',0x2C:'LOOPZ',0x2E:'LOOPNZ',0x34:'MPY_ACCI'}.get(h)
        if T: return 2, T, (l16(b), i(n()))
        T = {0x02:'MOVB_ACC',0x09:'ADDB_ACC',0x19:'SUBB_ACC',0x29:'CLRC',0x31:'MPYB_P',0x35:'MPYB_ACC',0x3B:'SETC'}.get(h)
        if T: return 1, T, (i(b),)
        if h in (0x38,0x39): return 1, 'MOVB_AXMSB', (AX(h), l16(b))
        if h in (0x3C,0x3D): return 1, 'MOVB_M_AXLSB', (l16(b), AX(h))
        if h == 0x3A: return 1, 'MOVL_M_XAR', (l32(b), XAR(0))
        return 1, '??', (i(w),)
    if h < 0x80:
        if h < 0x50: return 1, 'TBIT', (l16(b), i(h & 15))
        if h < 0x52: return 1, 'ORB', (AX(h), i(b))
        if h < 0x54: return 1, 'CMPB', (AX(h), i(b))
        if h < 0x56: return 1, 'CMP_AX', (AX(h), l16(b))
        if h == 0x56:
            if b in X56_1: return 1, X56_1[b], ()
            if b in X56_2:
                k = X56_2[b]; return 2, k[0], ((l32 if k[1]=='l32' else l16)(n()),)
            n1 = m[pc+1]
            if b == 0x03: return 2, 'MOV_ACC_SH', (l16(n1), i((n1 >> 8) & 15))
            if b == 0x04: return 2, 'ADD_ACC_SH', (l16(n1), i((n1 >> 8) & 15))
            if b == 0x08: return 2, 'AND_ACCI', (i(n1), i(16))
            if b == 0x09: return 2, 'TCLR', (l16(n1), i((n1 >> 8) & 15))
            if b == 0x0D: return 2, 'TSET', (l16(n1), i((n1 >> 8) & 15))
            if b in (0x07,): return 2, 'MAC_XAR7', (l16(n1), i(n1 >> 8))
            if b in (0x4B,0x4D,0x4F): return 2, {0x4B:'DMAC',0x4D:'IMACL',0x4F:'QMACL'}[b], (l32(n1), i(n1 >> 8))
            if b in (0x2A,0x2B): return 2, 'MOV_M_AX_CC', (l16(n1), AX(b), ('cc', CC[(n1 >> 8) & 15]))
            if b == 0x2D: return 2, 'MOV_M_ACCSH', (l16(n1), i(((n1 >> 8) & 7)+1))
            if b == 0x2F: return 2, 'MOVH_M_ACCSH', (l16(n1), i(((n1 >> 8) & 7)+1))
            if b == 0x48: return 2, 'MOVL_M_ACC_CC', (l32(n1), ('cc', CC[(n1 >> 8) & 15]))
            if b in (0x70,0x71): return 1, 'FLIP', (AX(b),)
            if b in (0x72,0x73): return 2, 'MAX_AX', (AX(b), l16(n1))
            if b in (0x74,0x75): return 2, 'MIN_AX', (AX(b), l16(n1))
            t = b >> 4
            if t == 8: return 1, 'ASR64', (i((b & 15)+1),)
            if t == 9: return 1, 'LSR64', (i((b & 15)+1),)
            if t == 10: return 1, 'LSL64', (i((b & 15)+1),)
            if t == 11: return 2, 'MOVB_M_CC', (l16(n1), i(n1 >> 8), ('cc', CC[b & 15]))
            if t == 12: return 2, 'BF', (rel(), ('cc', CC[b & 15]))
            if t == 13: return 2, 'XB', (i(n1), ('cc', CC[b & 15]))
            if t == 14: return 2, 'XCALL', (i(n1), ('cc', CC[b & 15]))
            if t == 15: return 1, 'XRETC', (('cc', CC[b & 15]),)
            return 1, '??', (i(w),)
        if h == 0x57: return 1, 'MOVH_M_P', (l16(b),)
        if h < 0x5E: return 1, 'MOVZ_AR', (XAR(h), l16(b))
        if h < 0x60: return 1, 'MOV_AR', (AR(h), l16(b))
        if h < 0x70: return 1, 'SB', (('a', (pc + s8(b)) & 0x3FFFFF), ('cc', CC[h & 15]))
        if h < 0x72: return 1, 'XOR_AX', (AX(h), l16(b))
        if h < 0x74: return 1, 'ADD_M_AX', (l16(b), AX(h))
        if h < 0x76: return 1, 'SUB_M_AX', (l16(b), AX(h))
        if h == 0x77: return 1, 'NOP', (() if b == 0 else (l16(b),))
        if h == 0x76:
            if b in X76: return 1, X76[b], ()
            if b == 0x1F: return 2, 'MOVW_DP', (i(n()),)
            if b in (0x23,0x26,0x27,0x2F,0x3F): return 2, {0x23:'OR_IER',0x26:'AND_IER',0x27:'OR_IFR',0x2F:'AND_IFR',0x3F:'IACK'}[b], (i(n()),)
            if 0x40 <= b < 0x80: return 2, 'LCR', (('a', a22()),)
            if b >= 0x80: return 2, 'MOVL_XARI', (XAR(6 if b < 0xC0 else 7), ('a', a22()))
            return 1, '??', (i(w),)
        return 1, 'MOV_M_AR', (l16(b), AR(h))
    if h < 0xC0:
        T = {0x81:('ADD_ACC',l16),0x85:('MOV_ACC',l16),0x87:('MOVL_XT',l32),0x89:('AND_ACC',l16),0xA3:('MOVL_P',l32),0xA5:('DMOV',l16),0xA6:('MOVDL_XT',l32),
             0xA7:('MOVAD_T',l16),0xA9:('MOVL_M_P',l32),0xAB:('MOVL_M_XT',l32),0xAE:('SUB_ACC',l16),0xAF:('OR_ACC',l16),0xB1:('MOV_M_PM?',l16),0xB3:('MOVH_M_ACC1',l16),0xB7:('XOR_ACC',l16)}.get(h)
        if T: return 1, T[0], (T[1](b),)
        T = {0x8E:0,0x8B:1,0x86:2,0x82:3,0x8A:4,0x83:5}.get(h)
        if T is not None: return 1, 'MOVL_XAR', (XAR(T), l32(b))
        T = {0xB2:1,0xAA:2,0xA2:3,0xA8:4,0xA0:5}.get(h)
        if T is not None: return 1, 'MOVL_M_XAR', (l32(b), XAR(T))
        if h == 0x80: return 1, 'MOVZ_AR', (XAR(7), l16(b))
        if h == 0x88: return 1, 'MOVZ_AR', (XAR(6), l16(b))
        if h == 0x8C: return 2, 'MPY_PI', (l16(b), i(n()))
        if h == 0x8D: return 2, 'MOVL_XARI', (XAR(b >> 6), ('a', a22()))
        if h == 0x8F:
            if b < 0x80: return 2, 'MOVL_XARI', (XAR(4 + (b >> 6)), ('a', a22()))
            return 2, 'BAR', (rel(), AR((b >> 3) & 7), AR(b & 7), ('cc', 'NEQ' if b & 0x40 else 'EQ'))
        if h < 0x92: return 1, 'ANDB', (AX(h), i(b))
        if h < 0x94: return 1, 'MOV_AX', (AX(h), l16(b))
        if h < 0x96: return 1, 'ADD_AX', (AX(h), l16(b))
        if h < 0x98: return 1, 'MOV_M_AX', (l16(b), AX(h))
        if h < 0x9A: return 1, 'OR_M_AX', (l16(b), AX(h))
        if h < 0x9C: return 1, 'MOVB_AX', (AX(h), i(b))
        if h < 0x9E: return 1, 'ADDB_AX', (AX(h), i(s8(b)))
        if h < 0xA0: return 1, 'SUB_AX', (AX(h), l16(b))
        if h == 0xAD: return 1, 'MOVST0', (i(b),)
        if h in (0x84,0xA4,0xAC,0xB0,0xB4,0xBC): return 2, {0x84:'XMAC',0xA4:'XMACD',0xAC:'XPREAD',0xB0:'UOUT',0xB4:'IN',0xBC:'OUT'}[h], (l16(b), i(n()))
        if h == 0xB5: return 2, 'RPTB', (('a', pc + 2 + (b & 0x7F) - 0), (i(n()) if b & 0x80 else l16(n())))
        if h == 0xB6: return 1, 'MOVB_XAR', (XAR(7), i(b))
        if h == 0xBE: return 1, 'MOVB_XAR', (XAR(6), i(b))
        if 0xB8 <= h < 0xBC: return 1, 'MOVZ_DP', (i(w & 0x3FF),)
        if h in (0xBD,0xBF):
            n1 = n(); k = (n1 >> 2) & 15
            if (n1 >> 8) == 0x0F and (n1 & 0xC0) == 0 and 4 <= k < 12:
                return (2, 'MOV32_R_L', (R(k-4), l32(b))) if h == 0xBD else (2, 'MOV32_L_R', (l32(b), R(k-4)))
            return 2, ('MOV32_ABS_L' if h == 0xBD else 'MOV32_L_ABS'), (l32(b), i(n1))
        return 1, '??', (i(w),)
    if h < 0xE0:
        if h < 0xC2: return 1, 'AND_M_AX', (l16(b), AX(h))
        if h in (0xC2,0xC3): return 1, 'MOVL_M_XAR', (l32(b), XAR(6 + (h & 1)))
        if h in (0xC4,0xC5): return 1, 'MOVL_XAR', (XAR(6 + (h & 1)), l32(b))
        if h in (0xC6,0xC7): return 1, 'MOVB_AXLSB', (AX(h), l16(b))
        if h in (0xC8,0xC9): return 1, 'MOVB_M_AXMSB', (l16(b), AX(h))
        if h in (0xCA,0xCB): return 1, 'OR_AX', (AX(h), l16(b))
        if h in (0xCC,0xCD): return 2, 'AND_AXI', (AX(h), l16(b), i(n()))
        if h in (0xCE,0xCF): return 1, 'AND_AX', (AX(h), l16(b))
        if h < 0xD6: return 1, 'MOVB_XAR', (XAR(h - 0xD0), i(b))
        if h < 0xD8: return 1, 'MOVB_AR', (AR(h - 0xD0), i(b))
        return 1, ('SUBB_XAR' if b & 0x80 else 'ADDB_XAR'), (XAR(h - 0xD8), i(b & 0x7F))
    if h in (0xE0, 0xE3):
        n1 = n(); t = b >> 4; rf = (b >> 1) & 7; re = ((b & 1) << 2) | (n1 >> 14); rd = (n1 >> 11) & 7; ra = (n1 >> 8) & 7
        op = {0:'MPYF32',1:'ADDF32',2:'SUBF32',3:'MACF32_32',12:'MACF32_76'}.get(t)
        if op is None: return 2, '??', (i(w), i(n1))
        return 2, op + ('_ST' if h == 0xE0 else '_LD'), (R(rd), R(re), R(rf), l32(n1), R(ra))
    if h == 0xE2:
        n1 = n(); ra = (n1 >> 8) & 7
        if b in E2R: return 2, E2R[b], (R(n1), R(n1 >> 3))
        if b in (0x74, 0x7C): return 2, ('DIVF32' if b == 0x74 else 'QUADF32'), (R(n1), R(n1 >> 3), R(n1 >> 6)) + ((R(n1 >> 9),) if b == 0x7C else ())
        if b == 0x00: return 2, 'MOV32_M_STF', (l32(n1),)
        if b == 0x03: return 2, 'MOV32_M_R', (l32(n1), R(ra))
        if b == 0x13: return 2, 'MOV16_M_R', (l16(n1), R(ra))
        if b == 0x23: return 2, 'MOVD32', (R(ra), l32(n1))
        if b == 0x50: return 2, 'MACF32_RPT', (l32(n1),)
        if b == 0x80: return 2, 'MOV32_STF_M', (l32(n1),)
        if b == 0x84: return 2, 'UI32TOF32_M', (R(ra), l32(n1))
        if b == 0x88: return 2, 'I32TOF32_M', (R(ra), l32(n1))
        if b == 0xC4: return 2, 'UI16TOF32_M', (R(ra), l16(n1))
        if b == 0xC8: return 2, 'I16TOF32_M', (R(ra), l16(n1))
        if b >> 4 == 0xA: return 2, 'MOV32_R_M', (R(ra), l32(n1), ('cc', CF[b & 15]))
        return 2, '??', (i(w), i(n1))
    if h == 0xE5:
        if b == 0x62: return 1, 'RESTORE', ()
        if b == 0x63: return 1, 'ZEROA', ()
        if b >> 4 == 8: return 1, 'TESTTF', (('cc', CF[b & 15]),)
        if 0x90 <= b < 0x98: return 1, 'ZERO', (R(b),)
        if 0xA0 <= b < 0xA8: return 1, 'CMPF32I', (R(b), ('f', 0))
        return 1, '??', (i(w),)
    if h == 0xE6:
        n1 = n()
        if b < 0x40: return 2, 'SETFLG', (i((b & 0x3F) | ((n1 >> 11) << 6)), i(n1 & 0x7FF))
        if b < 0x80: return 2, 'SAVE', (i((b & 0x3F) | ((n1 >> 11) << 6)), i(n1 & 0x7FF))
        if b in E6R: return 2, E6R[b], (R(n1), R(n1 >> 3))
        if b == 0x8C: return 2, 'F32TOI16' + ('R' if n1 >> 15 else ''), (R(n1), R(n1 >> 3))
        if b == 0x8E: return 2, 'F32TOUI16' + ('R' if n1 >> 15 else ''), (R(n1), R(n1 >> 3))
        if b in (0x9C, 0x9D): return 2, ('MAXF32_MV' if b == 0x9C else 'MINF32_MV'), (R(n1), R(n1 >> 3), R(n1 >> 6), R(n1 >> 9))
        t = b >> 4
        if t == 0xA: return 2, 'NEGF32', (R(n1), R(n1 >> 3), ('cc', CF[b & 15]))
        if t == 0xC: return 2, 'MOV32_R_R', (R(n1), R(n1 >> 3), ('cc', CF[b & 15]))
        if t == 0xE: return 2, 'SWAPF', (R(n1), R(n1 >> 3), ('cc', CF[b & 15]))
        return 2, '??', (i(w), i(n1))
    if h == 0xE7:
        n1 = n(); t = b >> 4
        if b in (0x00, 0x10, 0x20): return 2, ('MPYF32', 'ADDF32', 'SUBF32')[t], (R(n1), R(n1 >> 3), R(n1 >> 6))
        if t in (4, 5): return 2, 'MPYF32_' + ('ADD' if t == 4 else 'SUB'), (R(n1), R(n1 >> 3), R(n1 >> 6), R(n1 >> 9), R(n1 >> 12), R(((b & 3) << 1) | (n1 >> 15)))
        return 2, '??', (i(w), i(n1))
    if h == 0xE8:
        n1 = n()
        if b >= 0x40: return 2, (None, 'MPYF32I', 'ADDF32I', 'SUBF32I')[b >> 6], (R(n1), f16(((b & 0x3F) << 10) | (n1 >> 6)), R(n1 >> 3))
        v = ((b & 7) << 13) | (n1 >> 3); k = b >> 3
        if k == 0: return 2, 'MOVIZ', (R(n1), f16(v))
        if k == 1: return 2, 'MOVXI', (R(n1), i(v))
        if k == 2: return 2, 'CMPF32I', (R(n1), f16(v))
        if k == 4: return 2, 'MAXF32I', (R(n1), f16(v))
        if k == 6: return 2, 'MINF32I', (R(n1), f16(v))
        return 2, '??', (i(w), i(n1))
    if h in (0xEA, 0xEB): return 1, 'SUBR_M_AX', (l16(b), AX(h))
    if 0xEC <= h < 0xF0: return 1, 'SB', (('a', (pc + s8(b)) & 0x3FFFFF), ('cc', ('EQ', 'NEQ', 'TC', 'NTC')[h - 0xEC]))
    if h in (0xF0, 0xF1): return 1, 'XORB', (AX(h), i(b))
    if h in (0xF2, 0xF3): return 1, 'XOR_M_AX', (l16(b), AX(h))
    if h == 0xF4: return 2, 'MOV_ABS_M', (l16(b), i(n()))
    if h == 0xF5: return 2, 'MOV_M_ABS', (l16(b), i(n()))
    if h == 0xF6: return 1, 'RPT', (i(b),)
    if h == 0xF7: return 1, 'RPT', (l16(b),)
    if 0xF8 <= h < 0xFC: return 1, 'MOV_DP', (i(w & 0x3FF),)
    if h == 0xFC: return 1, 'ADRK', (i(b),)
    if h == 0xFD: return 1, 'SBRK', (i(b),)
    if h == 0xFE: return 1, ('SUBB_SP' if b & 0x80 else 'ADDB_SP'), (i(b & 0x7F),)
    if h == 0xFF:
        t = b >> 4
        if t < 3: return 2, ('SUB_ACCI', 'ADD_ACCI', 'MOV_ACCI')[t], (i(n()), i(b & 15))
        if t == 3: return 1, 'LSL_ACC', (i((b & 15)+1),)
        if t == 4: return 1, 'SFR_ACC', (i((b & 15)+1),)
        T = {0x50:'LSL_ACC_T',0x51:'SFR_ACC_T',0x52:'ROR',0x53:'ROL',0x54:'NEG_ACC',0x55:'NOT_ACC',0x56:'ABS_ACC',0x57:'SAT_ACC',0x58:'TEST_ACC',0x59:'CMPL_ACC_P',0x5A:'MOVL_P_ACC',
             0xF0:'PUSH_RB',0xF1:'POP_RB',0xFF:'ITRAP1'}.get(b)
        if T: return 1, T, ()
        if b in (0x5C,0x5D): return 1, 'NEG_AX', (AX(b),)
        if b in (0x5E,0x5F): return 1, 'NOT_AX', (AX(b),)
        if 0x62 <= b < 0x68: return 1, ('LSR','ASR','LSL')[(b - 0x62) >> 1] + '_AX_T', (AX(b),)
        if 0x68 <= b < 0x70: return 1, 'SPM', (i([1,0,-1,-2,-3,-4,-5,-6][b - 0x68]),)
        if t == 7: return 1, 'NORM', (XAR(b), i(1 if b & 8 else -1))
        if 0x80 <= b < 0xE0: return 1, ('LSL','ASR','LSR')[(b - 0x80) >> 5] + '_AX', (AX(b >> 4), i((b & 15)+1))
        if t == 14: return 2, 'B', (rel(), ('cc', CC[b & 15]))
        return 1, '??', (i(w),)
    return 1, '??', (i(w),)
