$convId = Get-Random -Minimum 100000 -Maximum 999999
$body = @{
  active_agent_bot = $true
  message_type = "incoming"
  content = "Hola, quiero cotizar 10 litros de Glisato"
  account = @{ id = 123 }
  conversation = @{
    id = $convId
    channel = "Channel::Api"
    meta = @{ assignee = $null }
    messages = @(
      @{ attachments = @() }
    )
  }
} | ConvertTo-Json -Depth 5

Invoke-RestMethod -Method Post -Uri "http://127.0.0.1:7000/disparador-agente-ai" -ContentType "application/json" -Body $body
