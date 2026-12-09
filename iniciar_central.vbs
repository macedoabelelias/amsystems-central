Option Explicit

Dim WshShell, FSO
Dim pasta, python, manage, chrome
Dim urlLocal, urlPublic, comando
Dim i

Set WshShell = CreateObject("WScript.Shell")
Set FSO = CreateObject("Scripting.FileSystemObject")

pasta = "C:\amsystems-central"
python = pasta & "\.venv\Scripts\python.exe"
manage = pasta & "\manage.py"
chrome = "C:\Program Files\Google\Chrome\Application\chrome.exe"

urlLocal = "http://127.0.0.1:8001/"
urlPublic = "https://central.amsystems.com.br/"

If Not FSO.FileExists(python) Then
    MsgBox "Python nao encontrado:" & vbCrLf & python, vbCritical
    WScript.Quit
End If

If Not FSO.FileExists(manage) Then
    MsgBox "manage.py nao encontrado.", vbCritical
    WScript.Quit
End If

' Verifica se o Django ja esta respondendo.
If Not ServidorRespondendo() Then

    comando = """" & python & """ """ & manage & _
              """ runserver 127.0.0.1:8001 --noreload"

    WshShell.Run comando, 0, False

    ' Aguarda o servidor iniciar, por ate 60 segundos.
    For i = 1 To 60
        WScript.Sleep 1000

        If ServidorRespondendo() Then
            Exit For
        End If
    Next

End If

If Not ServidorRespondendo() Then
    MsgBox "A Central nao respondeu na porta 8001." & vbCrLf & _
           "Verifique o ambiente Django.", vbCritical
    WScript.Quit
End If

' Abre a Central no navegador.
If FSO.FileExists(chrome) Then
    WshShell.Run """" & chrome & """ " & urlPublic, 1, False
Else
    WshShell.Run urlPublic, 1, False
End If

Function ServidorRespondendo()

    Dim http, status

    ServidorRespondendo = False

    On Error Resume Next

    Set http = CreateObject("WinHttp.WinHttpRequest.5.1")

    http.Option(6) = False
    http.SetTimeouts 1000, 1000, 1000, 1000
    http.Open "GET", urlLocal, False
    http.Send

    status = http.Status

    If Err.Number = 0 Then
        If status >= 200 And status < 500 Then
            ServidorRespondendo = True
        End If
    End If

    Err.Clear
    Set http = Nothing

    On Error GoTo 0

End Function
