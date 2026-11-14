' ConvertX Arabic Desktop Launcher (Silent - No Console Window)
' Runs the backend server and opens the app in browser

Dim shell, fso, scriptPath, psPath, rootDir
Set shell = CreateObject("WScript.Shell")
Set fso = CreateObject("Scripting.FileSystemObject")

' Get paths
scriptPath = fso.GetParentFolderName(WScript.ScriptFullName)
rootDir = fso.GetParentFolderName(fso.GetParentFolderName(scriptPath))
psPath = fso.BuildPath(scriptPath, "ConvertX-Launcher.ps1")

' Run PowerShell launcher hidden
shell.Run "powershell.exe -ExecutionPolicy Bypass -File """ & psPath & """", 0, False
