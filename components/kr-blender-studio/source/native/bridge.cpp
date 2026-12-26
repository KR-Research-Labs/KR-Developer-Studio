#include <iostream>
#include <string>
#ifdef _WIN32
#ifndef NOMINMAX
#define NOMINMAX
#endif
#include <windows.h>
static std::wstring quote(const std::wstring& s) {
    std::wstring r=L"\""; size_t n=0;
    for (wchar_t c:s) {
        if(c==L'\\') { ++n; continue; }
        if(c==L'"') { r.append(n*2+1,L'\\'); r+=c; }
        else { r.append(n,L'\\'); r+=c; }
        n=0;
    }
    r.append(n*2,L'\\'); return r+L'"';
}
int wmain(int argc,wchar_t** argv) {
    if(argc!=4) { std::cerr<<"usage: bridge blender worker job\n"; return 2; }
    std::wstring cmd=quote(argv[1])+L" --background --factory-startup --disable-autoexec --python-exit-code 17 --python "+quote(argv[2])+L" -- "+quote(argv[3]);
    HANDLE job=CreateJobObjectW(nullptr,nullptr);
    if(!job) return 3;
    JOBOBJECT_EXTENDED_LIMIT_INFORMATION lim{};
    lim.BasicLimitInformation.LimitFlags=JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE;
    if(!SetInformationJobObject(job,JobObjectExtendedLimitInformation,&lim,sizeof(lim))) { CloseHandle(job); return 3; }
    STARTUPINFOW si{}; si.cb=sizeof(si); PROCESS_INFORMATION pi{};
    si.dwFlags=STARTF_USESTDHANDLES;
    si.hStdInput=GetStdHandle(STD_INPUT_HANDLE); si.hStdOutput=GetStdHandle(STD_OUTPUT_HANDLE); si.hStdError=GetStdHandle(STD_ERROR_HANDLE);
    if(!CreateProcessW(argv[1],cmd.data(),nullptr,nullptr,TRUE,CREATE_SUSPENDED,nullptr,nullptr,&si,&pi)) { CloseHandle(job); return 4; }
    if(!AssignProcessToJobObject(job,pi.hProcess) || ResumeThread(pi.hThread)==static_cast<DWORD>(-1)) {
        TerminateProcess(pi.hProcess,5); CloseHandle(pi.hThread); CloseHandle(pi.hProcess); CloseHandle(job); return 5;
    }
    DWORD code=6;
    if(WaitForSingleObject(pi.hProcess,INFINITE)==WAIT_OBJECT_0 && !GetExitCodeProcess(pi.hProcess,&code)) code=6;
    CloseHandle(pi.hThread); CloseHandle(pi.hProcess); CloseHandle(job);
    return code==0?0:1;
}
#else
#include <unistd.h>
#include <cerrno>
#include <cstring>
int main(int argc,char** argv) {
    if(argc!=4) { std::cerr<<"usage: bridge blender worker job\n"; return 2; }
    char a[]="--background",b[]="--factory-startup",c[]="--disable-autoexec",d[]="--python-exit-code",e[]="17",f[]="--python",g[]="--";
    char* args[]={argv[1],a,b,c,d,e,f,argv[2],g,argv[3],nullptr};
    execv(argv[1],args); std::cerr<<std::strerror(errno)<<'\n'; return 4;
}
#endif
