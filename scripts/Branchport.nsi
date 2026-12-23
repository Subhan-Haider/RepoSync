Unicode true
ManifestDPIAware true
RequestExecutionLevel user
!include MUI2.nsh
!include nsDialogs.nsh
!include LogicLib.nsh
!include FileFunc.nsh
!include WinVer.nsh
!include x64.nsh
!define KEY "Software\Microsoft\Windows\CurrentVersion\Uninstall\Branchport"
!define RUNKEY "Software\Microsoft\Windows\CurrentVersion\Run"
!define REPO "https://github.com/Subhan-Haider/Branchport"
!define BRIDGE "$PLUGINSDIR\Bridge.exe"
Name "Branchport"
Caption "Branchport Setup"
!ifndef OUTPUT
!define OUTPUT "..\dist\Branchport-Setup.exe"
!endif
OutFile "${OUTPUT}"
InstallDir "$LOCALAPPDATA\Programs\Branchport"
VIProductVersion "${NUMERIC}.0"
VIAddVersionKey "ProductName" "Branchport"
VIAddVersionKey "CompanyName" "Subhan-Haider (project maintainer)"
VIAddVersionKey "FileDescription" "Branchport Setup"
VIAddVersionKey "ProductVersion" "${VERSION}"
VIAddVersionKey "FileVersion" "${VERSION}"
VIAddVersionKey "LegalCopyright" "Apache License 2.0 | See included notices"
BrandingText "Branchport   /   ${VERSION}"
SetCompressor zlib
ShowInstDetails show
SetFont "Segoe UI" 9
!define MUI_ICON "..\assets\Branchport.ico"
!define MUI_UNICON "..\assets\Branchport.ico"
!define MUI_WELCOMEFINISHPAGE_BITMAP "..\build\welcome.bmp"
!define MUI_HEADERIMAGE
!define MUI_HEADERIMAGE_RIGHT
!define MUI_HEADERIMAGE_BITMAP "..\build\header.bmp"
!define MUI_BGCOLOR "FFFFFF"
!define MUI_TEXTCOLOR "202124"
!define MUI_INSTALLCOLORS "202124 F7F8FA"
!define MUI_ABORTWARNING
Var Machine
Var Child
Var Extract
Var Custom
Var Git
Var Desk
Var Menu
Var Startup
Var Sync
Var Updates
Var Notify
Var Launch
Var Keep
Var Prev
Var Stage
Var Opt1
Var Opt2
Var Opt3
Var Opt4
Var Opt5
Var Opt6
Var Opt7
Var Opt8
Var Choice
Var Scope
Var Label
Var Target
Var Dialog

!define MUI_WELCOMEPAGE_TITLE "Welcome to Branchport"
!define MUI_WELCOMEPAGE_TEXT "Version ${VERSION}   /   Windows x64$\r$\n$\r$\nBrowse GitHub projects, keep local copies in sync and back up your work across drives.$\r$\n$\r$\nChoose your folders and decide what runs in the background. You can change these settings later.$\r$\n$\r$\nMaintained by Subhan-Haider on GitHub."
!insertmacro MUI_PAGE_WELCOME
!define MUI_LICENSEPAGE_CHECKBOX
!define MUI_LICENSEPAGE_CHECKBOX_TEXT "I accept the terms of the license agreement"
!define MUI_LICENSEPAGE_TEXT_TOP "Apache License 2.0  /  Subhan-Haider (maintainer). Privacy and third-party notices follow the license."
!define MUI_LICENSEPAGE_BUTTON "Next >"
!insertmacro MUI_PAGE_LICENSE "..\build\agreement.txt"
Page custom Types TypesLeave
!define MUI_DIRECTORYPAGE_TEXT_TOP "Recommended folder  •  $Target$\r$\nChoose an empty local folder for a custom installation. Your repositories stay separate."
!define MUI_PAGE_CUSTOMFUNCTION_SHOW LocationShow
!define MUI_PAGE_CUSTOMFUNCTION_LEAVE LocationLeave
!insertmacro MUI_PAGE_DIRECTORY
Page custom Options OptionsLeave
Page custom Ready
!insertmacro MUI_PAGE_INSTFILES
!define MUI_FINISHPAGE_TITLE "Branchport is installed"
!define MUI_FINISHPAGE_TEXT "Version ${VERSION} is ready.$\r$\n$\r$\nOpen Branchport to connect GitHub and choose where to keep your projects."
!define MUI_FINISHPAGE_RUN
!define MUI_FINISHPAGE_RUN_FUNCTION LaunchApp
!define MUI_FINISHPAGE_RUN_TEXT "Launch Branchport"
!define MUI_FINISHPAGE_SHOWREADME
!define MUI_FINISHPAGE_SHOWREADME_FUNCTION OpenDocs
!define MUI_FINISHPAGE_SHOWREADME_TEXT "Open documentation"
!define MUI_FINISHPAGE_SHOWREADME_NOTCHECKED
!define MUI_PAGE_CUSTOMFUNCTION_SHOW FinishShow
!insertmacro MUI_PAGE_FINISH
!insertmacro MUI_UNPAGE_CONFIRM
!insertmacro MUI_UNPAGE_INSTFILES
!insertmacro MUI_UNPAGE_FINISH
!insertmacro MUI_LANGUAGE "English"

Function .onInit
 SetRegView 64
 InitPluginsDir
 SetOutPath "$PLUGINSDIR"
 File /oname=Bridge.exe "..\build\Bridge.exe"
 ${GetParameters} $0
 StrCpy $1 $0 9
 ${If} $1 == "/upgrade "
   SetSilent silent
   nsExec::ExecToStack '"${BRIDGE}" $0 "$EXEPATH"'
   Pop $1
   Pop $2
   SetErrorLevel $1
   Quit
 ${EndIf}
 StrCpy $Machine 0
 StrCpy $Child 0
 StrCpy $Extract 0
 StrCpy $Custom 0
 StrCpy $Desk 1
 StrCpy $Menu 1
 StrCpy $Launch 1
 StrCpy $Startup 0
 StrCpy $Sync 0
 StrCpy $Updates 0
 StrCpy $Notify 0
 StrCpy $Keep 0
 ${GetOptions} $0 "/extract" $1
 ${IfNot} ${Errors}
   StrCpy $Extract 1
   SetSilent silent
   Return
 ${EndIf}
 ${IfNot} ${AtLeastWin10}
 ${OrIfNot} ${RunningX64}
   MessageBox MB_ICONSTOP "Branchport requires Windows 10 or 11 with x64 application support."
   Abort
 ${EndIf}
 ${GetOptions} $0 "/shared=" $1
 ${IfNot} ${Errors}
   UserInfo::GetAccountType
   Pop $2
   ${If} $2 != "Admin"
     SetErrorLevel 1
     Quit
   ${EndIf}
   StrCpy $Child 1
   StrCpy $Machine 1
   StrCpy $Desk $1 1
   StrCpy $Menu $1 1 1
   StrCpy $INSTDIR "$PROGRAMFILES64\Branchport"
   SetShellVarContext all
   SetSilent silent
   Return
 ${EndIf}
 IfSilent 0 +3
 SetErrorLevel 1
 Quit
 ReadRegStr $0 HKCU "${KEY}" "DisplayVersion"
 ReadRegStr $1 HKLM "${KEY}" "DisplayVersion"
 ${If} $0 == ""
 ${AndIf} $1 != ""
   StrCpy $Machine 1
 ${EndIf}
 IfFileExists "$LOCALAPPDATA\Branchport\library.db" 0 +2
 StrCpy $Keep 1
FunctionEnd

Function Types
 !insertmacro MUI_HEADER_TEXT "Installation type" "Choose who can open Branchport and verify Git."
 nsDialogs::Create 1018
 Pop $Dialog
 ${NSD_CreateRadioButton} 0 0 100% 13u "Recommended    /    Use the default folder"
 Pop $0
 ${NSD_AddStyle} $0 ${WS_GROUP}
 ${NSD_CreateRadioButton} 0 16u 100% 13u "Custom    /    Choose a folder for your account"
 Pop $Choice
 ${NSD_CreateGroupBox} 0 34u 100% 48u "Install for"
 Pop $1
 ${NSD_AddStyle} $1 ${WS_GROUP}
 ${NSD_CreateRadioButton} 9u 46u 90% 13u "Only me   (no administrator permission required)"
 Pop $2
 ${NSD_AddStyle} $2 ${WS_GROUP}
 ${NSD_CreateRadioButton} 9u 63u 90% 13u "All users   (Program Files, administrator approval)"
 Pop $Scope
 ${If} $Custom == 1
   ${NSD_Check} $Choice
 ${Else}
   ${NSD_Check} $0
 ${EndIf}
 ${If} $Machine == 1
   ${NSD_Check} $Scope
 ${Else}
   ${NSD_Check} $2
 ${EndIf}
 ${NSD_CreateLabel} 0 91u 100% 25u "Git and Git Credential Manager let Branchport clone repositories and synchronize commits."
 Pop $0
 ${NSD_AddStyle} $0 ${WS_GROUP}
 ${NSD_CreateLabel} 0 118u 100% 19u "Checking Git..."
 Pop $Label
 Call Detect
 nsDialogs::Show
FunctionEnd

Function Detect
 nsExec::ExecToStack '"${BRIDGE}" git'
 Pop $0
 Pop $Git
 ${If} $0 != 0
   StrCpy $Git ""
   ${NSD_SetText} $Label "Git for Windows or Credential Manager is missing. Select Next for options."
 ${Else}
   ${NSD_SetText} $Label "$Git"
   SetCtlColors $Label 2761B8 transparent
 ${EndIf}
FunctionEnd

Function TypesLeave
 ${NSD_GetState} $Choice $Custom
 ${NSD_GetState} $Scope $Machine
 ${If} $Git == ""
   Call Detect
 ${EndIf}
 ${If} $Git == ""
   MessageBox MB_YESNO|MB_ICONQUESTION "Open the official Git for Windows download page? Install Git with Credential Manager in the default folder, then return and choose Next. No software will be installed automatically." IDNO +2
   ExecShell "open" "https://git-scm.com/download/win"
   Abort
 ${EndIf}
 ${If} $Machine == 1
   StrCpy $Target "$PROGRAMFILES64\Branchport"
   StrCpy $Custom 0
 ${Else}
   ReadRegStr $Target HKCU "${KEY}" "InstallLocation"
   StrCmp $Target "" 0 +2
   StrCpy $Target "$LOCALAPPDATA\Programs\Branchport"
 ${EndIf}
 ${If} $Prev != $Target
   StrCpy $INSTDIR $Target
   StrCpy $Prev $Target
 ${EndIf}
 ${If} $Custom == 0
   StrCpy $INSTDIR $Target
 ${EndIf}
FunctionEnd

Function LocationShow
 ${If} $Custom == 0
   GetDlgItem $0 $mui.DirectoryPage 1019
   EnableWindow $0 0
   GetDlgItem $0 $mui.DirectoryPage 1001
   EnableWindow $0 0
 ${EndIf}
FunctionEnd
Function LocationLeave
 nsExec::ExecToStack '"${BRIDGE}" check "$INSTDIR" $Machine ${BYTES}'
 Pop $0
 Pop $1
 ${If} $0 != 0
   MessageBox MB_ICONEXCLAMATION "Cannot use this location.$\r$\n$1$\r$\nClose any running installed copy before updating."
   Abort
 ${EndIf}
FunctionEnd

!macro Option id y text value
 ${NSD_CreateCheckbox} 0 ${y}u 100% 13u "${text}"
 Pop ${id}
 ${NSD_SetState} ${id} ${value}
!macroend
Function Options
 !insertmacro MUI_HEADER_TEXT "Additional options" "Background settings apply only to your Windows account."
 nsDialogs::Create 1018
 Pop $Dialog
 !insertmacro Option $Opt1 0 "Create a desktop shortcut" $Desk
 !insertmacro Option $Opt2 16 "Create a Start menu shortcut" $Menu
 !insertmacro Option $Opt7 32 "Launch Branchport after installation" $Launch
 !insertmacro Option $Opt8 51 "Keep existing startup, sync, update and notification preferences" $Keep
 !insertmacro Option $Opt3 69 "Start in the background when I sign in" $Startup
 !insertmacro Option $Opt4 85 "Sync every 15 minutes and keep running in the tray" $Sync
 !insertmacro Option $Opt5 101 "Download and install verified updates when idle in the tray" $Updates
 !insertmacro Option $Opt6 117 "Show desktop notifications" $Notify
 ${NSD_OnClick} $Opt8 StateChanged
 Push $Opt8
 Call StateChanged
 nsDialogs::Show
FunctionEnd
Function StateChanged
 Pop $0
 ${NSD_GetState} $Opt8 $Keep
 IntOp $0 1 - $Keep
 EnableWindow $Opt3 $0
 EnableWindow $Opt4 $0
 EnableWindow $Opt5 $0
 EnableWindow $Opt6 $0
FunctionEnd
Function OptionsLeave
 ${NSD_GetState} $Opt1 $Desk
 ${NSD_GetState} $Opt2 $Menu
 ${NSD_GetState} $Opt3 $Startup
 ${NSD_GetState} $Opt4 $Sync
 ${NSD_GetState} $Opt5 $Updates
 ${NSD_GetState} $Opt6 $Notify
 ${NSD_GetState} $Opt7 $Launch
 ${NSD_GetState} $Opt8 $Keep
FunctionEnd

!macro Selected value text
 ${If} ${value} == 1
   StrCpy $1 "$1${text}   "
 ${EndIf}
!macroend
Function Ready
 !insertmacro MUI_HEADER_TEXT "Ready to install" "Review your choices. Choose Back to make changes."
 nsDialogs::Create 1018
 Pop $Dialog
 StrCpy $0 "Recommended"
 ${If} $Custom == 1
   StrCpy $0 "Custom"
 ${EndIf}
 ${If} $Machine == 1
   StrCpy $0 "$0   /   All users   /   Administrator approval"
 ${Else}
   StrCpy $0 "$0   /   Current user"
 ${EndIf}
 StrCpy $1 ""
 !insertmacro Selected $Desk "Desktop shortcut"
 !insertmacro Selected $Menu "Start menu"
 !insertmacro Selected $Launch "Launch app"
 StrCpy $1 "$1$\r$\n"
 ${If} $Keep == 1
   StrCpy $1 "$1Keep existing background preferences"
 ${Else}
   !insertmacro Selected $Startup "Sign-in"
   !insertmacro Selected $Sync "Background sync"
   !insertmacro Selected $Updates "Auto updates"
   !insertmacro Selected $Notify "Notifications"
 ${EndIf}
 ${NSD_CreateLabel} 0 1u 100% 128u "Branchport ${VERSION}     /     ${MIB} MiB required$\r$\n$\r$\n$0$\r$\n$INSTDIR$\r$\n$\r$\nSelected options$\r$\n$1$\r$\n$\r$\n$Git"
 Pop $2
 nsDialogs::Show
FunctionEnd

Function FinishShow
 ${NSD_SetState} $mui.FinishPage.Run $Launch
FunctionEnd
Function LaunchApp
 retry:
 nsExec::ExecToStack '"${BRIDGE}" busy'
 Pop $0
 Pop $1
 ${If} $0 != 0
   MessageBox MB_RETRYCANCEL|MB_ICONINFORMATION "Installation is complete. To launch the new version, first exit this copy from the tray.$\r$\n$\r$\n$1$\r$\n$\r$\nChoose Retry after it exits, or Cancel to launch later." IDRETRY retry
   Return
 ${EndIf}
 SetOutPath "$INSTDIR"
 Exec '"$INSTDIR\Branchport.exe"'
FunctionEnd
Function OpenDocs
 ExecShell "open" "${REPO}#readme"
FunctionEnd
Function Preferences
 ${If} $Keep == 1
   Return
 ${EndIf}
 StrCpy $0 "false"
 StrCpy $1 "false"
 StrCpy $2 "false"
 StrCpy $3 "false"
 StrCpy $4 "false"
 ${If} $Startup == 1
   WriteRegStr HKCU "${RUNKEY}" "Branchport" '"$INSTDIR\Branchport.exe" --tray'
   StrCpy $0 "true"
   StrCpy $1 "true"
 ${Else}
   DeleteRegValue HKCU "${RUNKEY}" "Branchport"
 ${EndIf}
 ${If} $Sync == 1
   StrCpy $1 "true"
   StrCpy $2 "true"
 ${EndIf}
 ${If} $Updates == 1
   StrCpy $3 "true"
   StrCpy $1 "true"
 ${EndIf}
 ${If} $Notify == 1
   StrCpy $4 "true"
 ${EndIf}
 CreateDirectory "$LOCALAPPDATA\Branchport"
 FileOpen $5 "$LOCALAPPDATA\Branchport\setup-options.json" w
 FileWrite $5 '{"startup":$0,"background":$1,"sync":$2,"updates":$3,"notify":$4}'
 FileClose $5
FunctionEnd

Section "Branchport"
 ${If} $Machine == 1
 ${AndIf} $Child == 0
   DetailPrint "Waiting for administrator approval and shared installation..."
   nsExec::ExecToStack '"${BRIDGE}" elevate "$EXEPATH" "/S /shared=$Desk$Menu"'
   Pop $0
   Pop $1
   ${If} $0 != 0
     MessageBox MB_ICONSTOP "Shared installation did not finish. Check administrator approval, disk space and running copies. $1"
     SetErrorLevel 1
     Abort
   ${EndIf}
   Call Preferences
   Goto done
 ${EndIf}
 ${If} $Extract == 1
   IfFileExists "$INSTDIR\*.*" fail
   StrCpy $Stage "$INSTDIR"
 ${Else}
   nsExec::ExecToStack '"${BRIDGE}" check "$INSTDIR" $Machine ${BYTES}'
   Pop $0
   Pop $1
   StrCmp $0 0 +2
   Goto fail
   CreateDirectory "$INSTDIR"
   GetTempFileName $Stage "$INSTDIR"
   Delete "$Stage"
 ${EndIf}
 ClearErrors
 DetailPrint "Extracting application files and runtime components"
 SetOutPath "$Stage"
 File /r "${APP}\*.*"
 File "..\build\installed.files"
 WriteUninstaller "$Stage\Setup.exe"
 IfErrors fail
 ${If} $Extract == 1
   Goto done
 ${EndIf}
 SetOutPath "$PLUGINSDIR"
 DetailPrint "Installing Branchport and its libraries"
 nsExec::ExecToStack '"${BRIDGE}" commit "$INSTDIR" "$Stage"'
 Pop $0
 Pop $1
 StrCmp $0 0 +2
 Goto fail
 RMDir "$Stage"
 ${If} $Machine == 1
   FileOpen $0 "$INSTDIR\machine.install" w
   FileWrite $0 "${VERSION}"
   FileClose $0
 ${EndIf}
 SetOutPath "$INSTDIR"
 DetailPrint "Creating shortcuts"
 ${If} $Desk == 1
   CreateShortcut "$DESKTOP\Branchport.lnk" "$INSTDIR\Branchport.exe" "" "$INSTDIR\Branchport.exe" 0
 ${EndIf}
 ${If} $Menu == 1
   CreateShortcut "$SMPROGRAMS\Branchport.lnk" "$INSTDIR\Branchport.exe" "" "$INSTDIR\Branchport.exe" 0
 ${EndIf}
 ClearErrors
 DetailPrint "Registering the uninstaller"
 WriteRegStr SHCTX "${KEY}" "DisplayName" "Branchport"
 WriteRegStr SHCTX "${KEY}" "InstallLocation" "$INSTDIR"
 WriteRegStr SHCTX "${KEY}" "Publisher" "Subhan-Haider (project maintainer)"
 WriteRegStr SHCTX "${KEY}" "DisplayVersion" "${VERSION}"
 WriteRegStr SHCTX "${KEY}" "DisplayIcon" "$INSTDIR\Branchport.exe"
 WriteRegStr SHCTX "${KEY}" "HelpLink" "${REPO}/issues"
 WriteRegStr SHCTX "${KEY}" "URLInfoAbout" "${REPO}"
 WriteRegStr SHCTX "${KEY}" "UninstallString" '"$INSTDIR\Setup.exe"'
 WriteRegDWORD SHCTX "${KEY}" "EstimatedSize" ${KIB}
 IfErrors fail
 DetailPrint "Configuring selected startup options"
 ${If} $Child == 0
   Call Preferences
 ${EndIf}
 done:
 DetailPrint "Finalizing installation"
 SetErrorLevel 0
 Goto end
 fail:
 IfSilent +2
 MessageBox MB_ICONSTOP "Setup could not finish. Check that the location is writable, there is enough free space and Branchport has exited. $1"
 SetErrorLevel 1
 Abort
 end:
SectionEnd

Function un.onInit
 SetRegView 64
 ReadRegStr $0 HKLM "${KEY}" "InstallLocation"
 ${If} $0 == "$INSTDIR"
 ${AndIf} $0 == "$PROGRAMFILES64\Branchport"
   UserInfo::GetAccountType
   Pop $1
   ${If} $1 != "Admin"
     ExecShell "runas" "$INSTDIR\Setup.exe"
     Quit
   ${EndIf}
   SetShellVarContext all
 ${EndIf}
 ReadRegStr $0 SHCTX "${KEY}" "InstallLocation"
 ${If} $0 != "$INSTDIR"
   Abort
 ${EndIf}
FunctionEnd
Section "Uninstall"
 InitPluginsDir
 SetOutPath "$PLUGINSDIR"
 File /oname=Bridge.exe "..\build\Bridge.exe"
 nsExec::ExecToStack '"${BRIDGE}" remove-check "$INSTDIR"'
 Pop $0
 Pop $1
 ${If} $0 != 0
   IfSilent +2
   MessageBox MB_ICONSTOP "$1"
   SetErrorLevel 1
   Abort
 ${EndIf}
 SetOutPath "$TEMP"
 ClearErrors
 Delete "$INSTDIR\Branchport.exe"
 IfErrors 0 +3
 MessageBox MB_ICONSTOP "Exit Branchport from the tray before removing it."
 Abort
 !include "..\build\remove-files.nsh"
 Delete "$INSTDIR\Setup.exe"
 Delete "$INSTDIR\installed.files"
 Delete "$INSTDIR\machine.install"
 Delete "$DESKTOP\Branchport.lnk"
 Delete "$SMPROGRAMS\Branchport.lnk"
 ReadRegStr $0 HKCU "${RUNKEY}" "Branchport"
 ${If} $0 == '"$INSTDIR\Branchport.exe" --tray'
   DeleteRegValue HKCU "${RUNKEY}" "Branchport"
 ${EndIf}
 DeleteRegKey SHCTX "${KEY}"
 RMDir "$INSTDIR"
SectionEnd
