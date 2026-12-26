#define AppName "PC MASTER"
#ifndef AppVersion
  #define AppVersion "0.1.5"
#endif

[Setup]
AppId={{B83F1E6F-956E-4C8B-A6D3-DB098BC0E004}
AppName={#AppName}
AppVersion={#AppVersion}
AppPublisher=HaiDuong.hackato
AppPublisherURL=https://github.com/duongdvh/PC-MASTER
DefaultDirName={localappdata}\Programs\PC MASTER
DefaultGroupName=PC MASTER
UninstallDisplayIcon={app}\PC-MASTER.exe
OutputDir=..\dist
OutputBaseFilename=PC-MASTER-Setup
SetupIconFile=
PrivilegesRequired=lowest
DisableProgramGroupPage=yes
WizardStyle=modern
CloseApplications=yes
RestartApplications=no
Compression=lzma2
SolidCompression=yes

[Languages]
Name: "vietnamese"; MessagesFile: "compiler:Languages\Vietnamese.isl"

[Tasks]
Name: "desktopicon"; Description: "Tạo biểu tượng PC MASTER trên màn hình nền"; GroupDescription: "Lối tắt:"; Flags: unchecked

[Files]
Source: "..\dist\PC-MASTER.exe"; DestDir: "{app}"; Flags: ignoreversion

[Icons]
Name: "{autoprograms}\PC MASTER"; Filename: "{app}\PC-MASTER.exe"; WorkingDir: "{app}"
Name: "{autodesktop}\PC MASTER"; Filename: "{app}\PC-MASTER.exe"; WorkingDir: "{app}"; Tasks: desktopicon

[Run]
Filename: "{app}\PC-MASTER.exe"; Description: "Mở PC MASTER"; Flags: nowait postinstall skipifsilent

[Code]
var
  RemoveUserData: Boolean;

function InitializeUninstall(): Boolean;
begin
  RemoveUserData :=
    MsgBox(
      'Bạn có muốn xóa cả cấu hình và nhật ký PC MASTER của tài khoản Windows này không?' + #13#10 + #13#10 +
      'Chọn Có để xóa dữ liệu. Chọn Không để giữ lại, phòng khi bạn cài lại ứng dụng.',
      mbConfirmation, MB_YESNO
    ) = IDYES;
  Result := True;
end;

procedure CurUninstallStepChanged(CurUninstallStep: TUninstallStep);
begin
  if (CurUninstallStep = usPostUninstall) and RemoveUserData then
    DelTree(ExpandConstant('{userappdata}\PCMaster'), True, True, True);
end;
