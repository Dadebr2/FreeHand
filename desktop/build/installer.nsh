!macro customInit
  # The outer installer holds this handle even while waiting for its elevated child.
  ${IfNot} ${UAC_IsInnerInstance}
    System::Call 'kernel32::CreateNamedPipeW(w "\\.\pipe\Dadebr2.FreeHand.Acp.v1", \
      i 0x80001, i 8, i 1, i 0, i 0, i 0, p 0) p.r0'
    ${If} $0 == -1
      MessageBox MB_OK|MB_ICONEXCLAMATION "Close all Freehand conversations in T3 and retry the update." /SD IDOK
      SetErrorLevel 1
      Quit
    ${EndIf}
  ${EndIf}
!macroend
