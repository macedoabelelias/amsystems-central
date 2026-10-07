Set WshShell = CreateObject("WScript.Shell")

pasta = "C:\amsystems-central"
python = pasta & "\.venv\Scripts\python.exe"
manage = pasta & "\manage.py"

WshShell.CurrentDirectory = pasta

WshShell.Run """" & python & """ """ & manage & """ runserver 127.0.0.1:8001 --noreload", 0, False

WScript.Sleep 3000

WshShell.Run "http://127.0.0.1:8001/admin/", 1, False