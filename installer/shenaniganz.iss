; Shenaniganz installer - a tiny picker that downloads only the apps you select
; from the latest GitHub release, then installs them with Start Menu shortcuts.
;
; Compile one per app, pre-checking the app the user came for:
;   ISCC /DPreselect=peek /DAppLabel=Peek shenaniganz.iss

#ifndef Preselect
  #define Preselect "launcher"
#endif
#ifndef AppLabel
  #define AppLabel "Shenaniganz"
#endif

#ifndef AppIcon
  #define AppIcon "..\launcher\launcher.ico"
#endif
#define RepoBase "https://github.com/lordphotoatl-pixel/Shenaniganz/releases/download/latest"

[Setup]
AppId={{9F2C7A10-4B6E-4E3A-8C21-5D7E9A1B2C30}
AppName=Shenaniganz
AppVersion=1.0
AppPublisher=Shenaniganz
DefaultDirName={localappdata}\Shenaniganz
DisableProgramGroupPage=yes
DisableDirPage=yes
PrivilegesRequired=lowest
OutputDir=output
OutputBaseFilename={#AppLabel}-Setup
SetupIconFile={#AppIcon}
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
ArchitecturesInstallIn64BitMode=x64compatible
UninstallDisplayName=Shenaniganz

[Components]
Name: "launcher"; Description: "Shenaniganz Launcher - your hub for every app"
Name: "peek";     Description: "Peek - see your capture card, no lag"
Name: "holler";   Description: "Holler - stream everywhere at once"
Name: "stash";    Description: "Stash - clip the last moment instantly"
Name: "splice";   Description: "Splice - finish your clips fast"
Name: "banter";   Description: "Banter - record a podcast cleanly"
Name: "gloss";    Description: "Gloss - edit photos, no bloat"
Name: "doodle";   Description: "Doodle - make graphics on a clear canvas"
Name: "flaunt";   Description: "Flaunt - model comp card maker"
Name: "morph";    Description: "Morph - batch convert and resize images"
Name: "booked";   Description: "Booked - track auditions and bookings"
Name: "blip";     Description: "Blip - turn audio into a waveform video"
Name: "slate";    Description: "Slate - record self-tapes with a teleprompter"

[Icons]
Name: "{autoprograms}\Shenaniganz\Shenaniganz Launcher"; Filename: "{app}\Shenaniganz\Shenaniganz.exe"; Components: launcher
Name: "{autodesktop}\Shenaniganz";                       Filename: "{app}\Shenaniganz\Shenaniganz.exe"; Components: launcher
Name: "{autoprograms}\Shenaniganz\Peek";   Filename: "{app}\Peek\Peek.exe";     Components: peek
Name: "{autoprograms}\Shenaniganz\Holler"; Filename: "{app}\Holler\Holler.exe"; Components: holler
Name: "{autoprograms}\Shenaniganz\Stash";  Filename: "{app}\Stash\Stash.exe";   Components: stash
Name: "{autoprograms}\Shenaniganz\Splice"; Filename: "{app}\Splice\Splice.exe"; Components: splice
Name: "{autoprograms}\Shenaniganz\Banter"; Filename: "{app}\Banter\Banter.exe"; Components: banter
Name: "{autoprograms}\Shenaniganz\Gloss";  Filename: "{app}\Gloss\Gloss.exe";   Components: gloss
Name: "{autoprograms}\Shenaniganz\Doodle"; Filename: "{app}\Doodle\Doodle.exe"; Components: doodle
Name: "{autoprograms}\Shenaniganz\Flaunt"; Filename: "{app}\Flaunt\Flaunt.exe"; Components: flaunt
Name: "{autoprograms}\Shenaniganz\Morph";  Filename: "{app}\Morph\Morph.exe";   Components: morph
Name: "{autoprograms}\Shenaniganz\Booked"; Filename: "{app}\Booked\Booked.exe"; Components: booked
Name: "{autoprograms}\Shenaniganz\Blip";   Filename: "{app}\Blip\Blip.exe";     Components: blip
Name: "{autoprograms}\Shenaniganz\Slate";  Filename: "{app}\Slate\Slate.exe";   Components: slate

[UninstallDelete]
Type: filesandordirs; Name: "{app}"

[Code]
var
  DownloadPage: TDownloadWizardPage;

procedure InitializeWizard;
var
  i: Integer;
begin
  DownloadPage := CreateDownloadPage(SetupMessage(msgWizardPreparing), SetupMessage(msgPreparingDesc), nil);
  for i := 0 to WizardForm.ComponentsList.Items.Count - 1 do
    WizardForm.ComponentsList.Checked[i] := False;
  WizardSelectComponents('{#Preselect}');
end;

procedure AddDL(Comp, Zip: String);
begin
  if IsComponentSelected(Comp) then
    DownloadPage.Add('{#RepoBase}/' + Zip, Zip, '');
end;

function NextButtonClick(CurPageID: Integer): Boolean;
begin
  Result := True;
  if CurPageID = wpReady then
  begin
    DownloadPage.Clear;
    AddDL('launcher', 'Shenaniganz-Windows.zip');
    AddDL('peek',     'Peek-Windows.zip');
    AddDL('holler',   'Holler-Windows.zip');
    AddDL('stash',    'Stash-Windows.zip');
    AddDL('splice',   'Splice-Windows.zip');
    AddDL('banter',   'Banter-Windows.zip');
    AddDL('gloss',    'Gloss-Windows.zip');
    AddDL('doodle',   'Doodle-Windows.zip');
    AddDL('flaunt',   'Flaunt-Windows.zip');
    AddDL('morph',    'Morph-Windows.zip');
    AddDL('booked',   'Booked-Windows.zip');
    AddDL('blip',     'Blip-Windows.zip');
    AddDL('slate',    'Slate-Windows.zip');
    DownloadPage.Show;
    try
      try
        DownloadPage.Download;
      except
        SuppressibleMsgBox(AddPeriod(GetExceptionMessage), mbCriticalError, MB_OK, IDOK);
        Result := False;
      end;
    finally
      DownloadPage.Hide;
    end;
  end;
end;

procedure Unzip(Zip: String);
var
  RC: Integer;
begin
  Exec('powershell.exe',
    '-NoProfile -ExecutionPolicy Bypass -Command "Expand-Archive -LiteralPath ''' + ExpandConstant('{tmp}\') + Zip + ''' -DestinationPath ''' + ExpandConstant('{app}') + ''' -Force"',
    '', SW_HIDE, ewWaitUntilTerminated, RC);
end;

procedure CurStepChanged(CurStep: TSetupStep);
begin
  if CurStep = ssInstall then
  begin
    ForceDirectories(ExpandConstant('{app}'));
    if IsComponentSelected('launcher') then Unzip('Shenaniganz-Windows.zip');
    if IsComponentSelected('peek')     then Unzip('Peek-Windows.zip');
    if IsComponentSelected('holler')   then Unzip('Holler-Windows.zip');
    if IsComponentSelected('stash')    then Unzip('Stash-Windows.zip');
    if IsComponentSelected('splice')   then Unzip('Splice-Windows.zip');
    if IsComponentSelected('banter')   then Unzip('Banter-Windows.zip');
    if IsComponentSelected('gloss')    then Unzip('Gloss-Windows.zip');
    if IsComponentSelected('doodle')   then Unzip('Doodle-Windows.zip');
    if IsComponentSelected('flaunt')   then Unzip('Flaunt-Windows.zip');
    if IsComponentSelected('morph')    then Unzip('Morph-Windows.zip');
    if IsComponentSelected('booked')   then Unzip('Booked-Windows.zip');
    if IsComponentSelected('blip')     then Unzip('Blip-Windows.zip');
    if IsComponentSelected('slate')    then Unzip('Slate-Windows.zip');
  end;
end;
