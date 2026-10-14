
Set WshShell = CreateObject("WScript.Shell")

pasta = "C:\amsystems-central"
python = pasta & "\.venv\Scripts\python.exe"
manage = pasta & "\manage.py"
url = "http://127.0.0.1:8001/"

WshShell.CurrentDirectory = pasta

' Verifica se a Central ja esta respondendo
If Not CentralRespondendo(url) Then

    ' Inicia o Django somente se necessario
    WshShell.Run """" & python & """ """ & manage & """ runserver 127.0.0.1:8001 --noreload", 0, False

    ' Aguarda ate 20 segundos pela resposta
    tentativas = 0

    Do While Not CentralRespondendo(url) And tentativas < 40
        WScript.Sleep 500
        tentativas = tentativas + 1
    Loop

End If

If CentralRespondendo(url) Then

    ' Abre a Central em uma janela normal do Chrome
    WshShell.Run """C:\Program Files\Google\Chrome\Application\chrome.exe"" " & url, 1, False

Else

    MsgBox "A Central de Licenca nao respondeu na porta 8001." & vbCrLf & _
           "Verifique o servidor antes de tentar novamente.", _
           vbExclamation, "AM Systems"

End If

Function CentralRespondendo(endereco)
    On Error Resume Next

    Err.Clear
    Set requisicao = CreateObject("WinHttp.WinHttpRequest.5.1")
    requisicao.SetTimeouts 500, 500, 500, 1000
    requisicao.Open "GET", endereco, False
    requisicao.Send

    CentralRespondendo = (Err.Number = 0)

    Set requisicao = Nothing
    Err.Clear
    On Error GoTo 0
End Function
