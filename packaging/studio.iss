[Setup]
AppId=AnimationStudio.Miyazak1
AppName=Animation Studio
AppVersion=3.5.0
AppPublisher=Miyazak1
AppPublisherURL=https://github.com/Miyazak1/Animation-Studio
DefaultDirName={localappdata}\Programs\Animation Studio
PrivilegesRequired=lowest
ArchitecturesAllowed=x64compatible
MinVersion=10.0
OutputDir=..\dist
OutputBaseFilename=Animation-Studio-3.5.0-win-x64
SetupIconFile=..\studio-ui\Animation-Studio.ico
UninstallDisplayIcon={app}\AnimationStudio.exe
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
CreateUninstallRegKey=not IsTest
[Files]
Source: "{#SourceDir}\*"; DestDir: "{app}"; Flags: recursesubdirs ignoreversion
[Icons]
Name: "{userdesktop}\Animation Studio"; Filename: "{app}\AnimationStudio.exe"; WorkingDir: "{app}"; Check: not IsTest
Name: "{userprograms}\Animation Studio"; Filename: "{app}\AnimationStudio.exe"; WorkingDir: "{app}"; Check: not IsTest
[Run]
Filename: "{app}\AnimationStudio.exe"; Description: "Open Animation Studio"; Flags: nowait postinstall skipifsilent
[Code]
function IsTest: Boolean;
begin
  Result := ExpandConstant('{param:STUDIOTEST|0}') = '1';
end;
procedure CurStepChanged(Step: TSetupStep);
var rc: Integer;
begin
  if Step = ssPostInstall then begin
    if not Exec(ExpandConstant('{app}\.venv\Scripts\python.exe'), '-B examples\initialize.py', ExpandConstant('{app}'), SW_HIDE, ewWaitUntilTerminated, rc) or (rc <> 0) then
      RaiseException('Cannot initialize workspace. Check project files before retrying.');
  end;
end;
