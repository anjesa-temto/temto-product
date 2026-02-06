Option Explicit

Dim sh, fso, proj, script, pyw
Set sh  = CreateObject("WScript.Shell")
Set fso = CreateObject("Scripting.FileSystemObject")

' Project root = folder containing this VBS
proj = fso.GetParentFolderName(WScript.ScriptFullName)
script = proj & "\scripts\run_gui.py"

sh.CurrentDirectory = proj

' Prefer pythonw (no console). If not found, fall back to python.
pyw = "pythonw.exe"
On Error Resume Next
sh.Run pyw & " " & Chr(34) & script & Chr(34), 0, False
If Err.Number <> 0 Then
  Err.Clear
  sh.Run "python" & " " & Chr(34) & script & Chr(34), 0, False
End If
On Error GoTo 0
