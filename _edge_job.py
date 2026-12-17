"""Windows lifetime boundary for the isolated Edge UI tests (Windows 10+).

CreateProcess assigns the launcher to an unnamed job before its first instruction.
Edge can hand off to a new browser process and exit. Keep the job, not a PID, as
the ownership boundary. The handle is private to the Python test runner.
"""
import ctypes as ct
import subprocess
import time
from contextlib import contextmanager
from ctypes.wintypes import BOOL, DWORD, HANDLE, LPVOID, LPWSTR, WORD

kernel = ct.WinDLL("kernel32", use_last_error=True)
SIZE_T = ct.c_size_t
JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE = 0x2000
JobObjectExtendedLimitInformation = 9
JobObjectBasicAccountingInformation = 1
PROC_THREAD_ATTRIBUTE_JOB_LIST = 0x0002000D
EXTENDED_STARTUPINFO_PRESENT = 0x00080000


class BasicLimits(ct.Structure):
    _fields_ = [
        ("PerProcessUserTimeLimit", ct.c_int64), ("PerJobUserTimeLimit", ct.c_int64),
        ("LimitFlags", DWORD), ("MinimumWorkingSetSize", SIZE_T), ("MaximumWorkingSetSize", SIZE_T),
        ("ActiveProcessLimit", DWORD), ("Affinity", SIZE_T),
        ("PriorityClass", DWORD), ("SchedulingClass", DWORD),
    ]


class ExtendedLimits(ct.Structure):
    _fields_ = [
        ("BasicLimitInformation", BasicLimits), ("IoInfo", ct.c_uint64 * 6),
        ("ProcessMemoryLimit", SIZE_T), ("JobMemoryLimit", SIZE_T),
        ("PeakProcessMemoryUsed", SIZE_T), ("PeakJobMemoryUsed", SIZE_T),
    ]


class Accounting(ct.Structure):
    _fields_ = [
        ("Times", ct.c_int64 * 4), ("TotalPageFaultCount", DWORD), ("TotalProcesses", DWORD),
        ("ActiveProcesses", DWORD), ("TotalTerminatedProcesses", DWORD),
    ]


class StartupInfoEx(ct.Structure):
    _fields_ = [
        ("cb", DWORD), ("lpReserved", LPWSTR), ("lpDesktop", LPWSTR), ("lpTitle", LPWSTR),
        ("dwX", DWORD), ("dwY", DWORD), ("dwXSize", DWORD), ("dwYSize", DWORD),
        ("dwXCountChars", DWORD), ("dwYCountChars", DWORD), ("dwFillAttribute", DWORD),
        ("dwFlags", DWORD), ("wShowWindow", WORD), ("cbReserved2", WORD),
        ("lpReserved2", LPVOID), ("hStdInput", HANDLE), ("hStdOutput", HANDLE),
        ("hStdError", HANDLE), ("lpAttributeList", LPVOID),
    ]


class ProcessInfo(ct.Structure):
    _fields_ = [("hProcess", HANDLE), ("hThread", HANDLE), ("pid", DWORD), ("tid", DWORD)]


def _api(name, result, *args):
    fn = getattr(kernel, name)
    fn.argtypes = args
    fn.restype = result
    return fn


_create = _api("CreateJobObjectW", HANDLE, LPVOID, LPWSTR)
_set = _api("SetInformationJobObject", BOOL, HANDLE, DWORD, LPVOID, DWORD)
_query = _api("QueryInformationJobObject", BOOL, HANDLE, DWORD, LPVOID, DWORD, LPVOID)
_terminate = _api("TerminateJobObject", BOOL, HANDLE, DWORD)
_close = _api("CloseHandle", BOOL, HANDLE)
_init = _api("InitializeProcThreadAttributeList", BOOL, LPVOID, DWORD, DWORD, ct.POINTER(SIZE_T))
_update = _api("UpdateProcThreadAttribute", BOOL, LPVOID, DWORD, SIZE_T, LPVOID, SIZE_T, LPVOID, LPVOID)
_delete = _api("DeleteProcThreadAttributeList", None, LPVOID)
_launch = _api("CreateProcessW", BOOL, LPWSTR, LPWSTR, LPVOID, LPVOID, BOOL, DWORD,
               LPVOID, LPWSTR, ct.POINTER(StartupInfoEx), ct.POINTER(ProcessInfo))


def _check(result):
    if not result:
        raise ct.WinError(ct.get_last_error())
    return result


def _start(job, args):
    size = SIZE_T()
    _init(None, 1, 0, ct.byref(size))  # Size query intentionally fails with ERROR_INSUFFICIENT_BUFFER.
    if not size.value:
        raise ct.WinError(ct.get_last_error())
    attributes = ct.create_string_buffer(size.value)
    _check(_init(attributes, 1, 0, ct.byref(size)))
    try:
        handles = (HANDLE * 1)(job)
        _check(_update(attributes, 0, PROC_THREAD_ATTRIBUTE_JOB_LIST,
                       handles, ct.sizeof(handles), None, None))
        info = StartupInfoEx(cb=ct.sizeof(StartupInfoEx), lpAttributeList=ct.addressof(attributes))
        proc = ProcessInfo()
        cmd = ct.create_unicode_buffer(subprocess.list2cmdline(args))
        _check(_launch(args[0], cmd, None, None, False, EXTENDED_STARTUPINFO_PRESENT,
                       None, None, ct.byref(info), ct.byref(proc)))
        _close(proc.hThread)
        _close(proc.hProcess)
        return proc.pid
    finally:
        _delete(attributes)


def _empty(job, timeout):
    stats = Accounting()
    deadline = time.monotonic() + timeout
    while True:
        _check(_query(job, JobObjectBasicAccountingInformation, ct.byref(stats), ct.sizeof(stats), None))
        if not stats.ActiveProcesses:
            return True
        if time.monotonic() >= deadline:
            return False
        time.sleep(.05)


@contextmanager
def edge_job(args):
    """No fallback to an unmanaged browser if the OS cannot attach the job."""
    job = _check(_create(None, None))
    try:
        limits = ExtendedLimits()
        limits.BasicLimitInformation.LimitFlags = JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE
        _check(_set(job, JobObjectExtendedLimitInformation, ct.byref(limits), ct.sizeof(limits)))
        pid = _start(job, args)
        try:
            yield pid
        finally:
            if not _empty(job, 2):
                _check(_terminate(job, 1))
                if not _empty(job, 5):
                    raise RuntimeError("Edge 测试进程组未能退出")
    finally:
        _check(_close(job))
