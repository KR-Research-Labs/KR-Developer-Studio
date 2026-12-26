# MRE AXIOMA Component

This component couples the `mre-axioma` Antigravity plugin to the separately
versioned [MathResearchEngine](https://github.com/kruemmel-python/MathResearchEngine).
The engine's canonical `research.sqlite` corpus is mandatory and is stored in
Git LFS in the MathResearchEngine repository.

Prepare an offline installer payload before building a KR Developer Studio
release:

```powershell
& .\components\mre-axioma\PREPARE_OFFLINE_COMPONENT.ps1
```

This produces the ignored `components\mre-axioma\project` staging tree. The
KR installer copies that tree and the plugin together; it rejects a package
that does not contain both `project\data\math_re\research.sqlite` and the
native `project\build-axioma\Release\math_research_v03.exe`.
