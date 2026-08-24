; installer.iss — instalador Windows (Inno Setup 6). Compile DEPOIS do PyInstaller.
; Requer: dist\scribd2pdf\ gerado por `pyinstaller scribd2pdf.spec`
[Setup]
AppName=scribd2pdf
AppVersion=1.1.0
DefaultDirName={autopf}\scribd2pdf
DefaultGroupName=scribd2pdf
OutputDir=dist
OutputBaseFilename=scribd2pdf-setup
PrivilegesRequired=lowest
Compression=lzma2/ultra64
InternalCompressLevel=ultra
SolidCompression=yes

[Files]
Source: "dist\scribd2pdf\*"; DestDir: "{app}"; Flags: recursesubdirs ignoreversion

[Icons]
Name: "{group}\scribd2pdf"; Filename: "{app}\scribd2pdf.exe"
Name: "{autodesktop}\scribd2pdf"; Filename: "{app}\scribd2pdf.exe"; Tasks: desktopicon

[Tasks]
Name: "desktopicon"; Description: "Criar atalho na área de trabalho"; Flags: unchecked

[Run]
Filename: "{app}\scribd2pdf.exe"; Description: "Abrir agora"; Flags: nowait postinstall skipifsilent
