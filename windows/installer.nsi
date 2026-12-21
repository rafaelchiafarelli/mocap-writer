; The writer's installer (installer/setup/1), built by installer.sh:
;   makensis -DVERSION=... -DPROGRAM=<program folder> -DFILES=<files.nsh>
;            -DSIZE=<KB> -DOUT=<setup.exe>
; For the current user, with no administrator prompt. files.nsh deletes each
; installed file by name, so nothing else is ever removed.
Unicode true
ManifestDPIAware true
RequestExecutionLevel user
SetCompressor zlib

!include "MUI2.nsh"
!include "FileFunc.nsh"
!include "LogicLib.nsh"

!define NAME "Mocap Writer"
!define KEY "Software\Microsoft\Windows\CurrentVersion\Uninstall\mocap-writer"

Name "${NAME}"
OutFile "${OUT}"
; no page to choose it: the folder is only the program's
InstallDir "$LOCALAPPDATA\Programs\mocap-writer"
BrandingText "${NAME} ${VERSION}"

!define MUI_ICON "${ICON}"
!define MUI_UNICON "${ICON}"
!define MUI_ABORTWARNING
!define MUI_WELCOMEPAGE_TITLE "${NAME} ${VERSION}"
!define MUI_WELCOMEPAGE_TEXT "This installs the writer for your Windows user.$\r$\n$\r$\nAnother version of it already here, newer or older, is replaced. Your films and settings are not touched."
!define MUI_FINISHPAGE_RUN "$INSTDIR\mocap-writer.exe"
!insertmacro MUI_PAGE_WELCOME
!insertmacro MUI_PAGE_COMPONENTS
!insertmacro MUI_PAGE_INSTFILES
!insertmacro MUI_PAGE_FINISH
!define MUI_UNCONFIRMPAGE_TEXT_TOP "The writer is removed. Your films, settings and recovery copies stay."
!insertmacro MUI_UNPAGE_CONFIRM
!insertmacro MUI_UNPAGE_INSTFILES
!insertmacro MUI_LANGUAGE "English"

; Windows keeps a running program's file closed for writing. Asks until the
; writer is closed; a silent run gives up (exit code 2)
!macro WAIT_CLOSED
  waitClosed:
    ${If} ${FileExists} "$INSTDIR\mocap-writer.exe"
      ClearErrors
      FileOpen $0 "$INSTDIR\mocap-writer.exe" a
      ${If} ${Errors}
        MessageBox MB_RETRYCANCEL|MB_ICONEXCLAMATION "The writer is open. Save your script, close the writer, then press Retry." /SD IDCANCEL IDRETRY waitClosed
        SetErrorLevel 2
        Quit
      ${EndIf}
      FileClose $0
    ${EndIf}
!macroend

Section "Writer (required)" main
  SectionIn RO
  !insertmacro WAIT_CLOSED

  ; the version already here removes its own files, by its own list
  ${If} ${FileExists} "$INSTDIR\uninstall.exe"
    ExecWait '"$INSTDIR\uninstall.exe" /S /UPGRADE _?=$INSTDIR' $0
    ${If} $0 <> 0
      MessageBox MB_OK|MB_ICONSTOP "The version already installed could not be removed. Nothing else was changed." /SD IDOK
      SetErrorLevel 3
      Quit
    ${EndIf}
  ${EndIf}

  ClearErrors
  SetOutPath "$INSTDIR"
  File /r "${PROGRAM}/*"
  ${If} ${Errors}
    MessageBox MB_OK|MB_ICONSTOP "Some of the program's files could not be written. Run this installer again." /SD IDOK
    SetErrorLevel 4
    Quit
  ${EndIf}
  WriteUninstaller "$INSTDIR\uninstall.exe"

  CreateShortcut "$SMPROGRAMS\${NAME}.lnk" "$INSTDIR\mocap-writer.exe"

  WriteRegStr HKCU "${KEY}" "DisplayName" "${NAME}"
  WriteRegStr HKCU "${KEY}" "DisplayVersion" "${VERSION}"
  WriteRegStr HKCU "${KEY}" "Publisher" "Mocap Studio"
  WriteRegStr HKCU "${KEY}" "DisplayIcon" "$INSTDIR\mocap-writer.exe"
  WriteRegStr HKCU "${KEY}" "InstallLocation" "$INSTDIR"
  WriteRegStr HKCU "${KEY}" "UninstallString" '"$INSTDIR\uninstall.exe"'
  WriteRegStr HKCU "${KEY}" "QuietUninstallString" '"$INSTDIR\uninstall.exe" /S'
  WriteRegDWORD HKCU "${KEY}" "EstimatedSize" ${SIZE}
  WriteRegDWORD HKCU "${KEY}" "NoModify" 1
  WriteRegDWORD HKCU "${KEY}" "NoRepair" 1
SectionEnd

Section "Desktop shortcut" desktop
  CreateShortcut "$DESKTOP\${NAME}.lnk" "$INSTDIR\mocap-writer.exe"
SectionEnd

; an update does not bring back a desktop shortcut that was removed
Function .onInit
  ${If} ${FileExists} "$INSTDIR\uninstall.exe"
  ${AndIfNot} ${FileExists} "$DESKTOP\${NAME}.lnk"
    !insertmacro UnselectSection ${desktop}
  ${EndIf}
FunctionEnd

Section "Uninstall"
  !insertmacro WAIT_CLOSED

  !include "${FILES}"

  ${GetParameters} $1
  ClearErrors
  ${GetOptions} $1 "/UPGRADE" $2
  ${If} ${Errors}
    Delete "$SMPROGRAMS\${NAME}.lnk"
    Delete "$DESKTOP\${NAME}.lnk"
    DeleteRegKey HKCU "${KEY}"
    Delete "$INSTDIR\uninstall.exe"
    SetOutPath "$TEMP"
    RMDir "$INSTDIR"
  ${EndIf}
  SetErrorLevel 0
SectionEnd
