# IPD Code Security (ICS): instalador para Windows (PowerShell 5.1 ou 7).
#
#   irm https://raw.githubusercontent.com/oficina-ipd/ipd-code-security/main/instalar.ps1 | iex
#   powershell -ExecutionPolicy Bypass -File instalar.ps1 [-Destino PASTA] [-Versao v0.1.0]
#
# O que faz: copia a pasta da skill para a pasta de skills de cada agente de IA que achar.
# O que não faz: não pede administrador, não instala dependências e não mexe em nada fora
# dessas pastas. Uma instalação anterior vai para ~\.ics-backup antes de ser trocada.
#
# ICS_ORIGEM (opcional): endereço ou caminho de outro pacote .zip, para testes e espelhos.

param(
    [string[]]$Destino = @(),
    [string]$Versao = ""
)

function Install-IpdCodeSecurity {
    param(
        [string[]]$Destino = @(),
        [string]$Versao = "",
        [string]$Aqui = ""
    )

    $ErrorActionPreference = "Stop"
    $ProgressPreference = "SilentlyContinue"
    $repo = "oficina-ipd/ipd-code-security"
    $nome = "ipd-code-security"
    $estado = @{ Backup = $null; Guardadas = 0; Tmp = $null; Fonte = $null }
    $destinos = New-Object System.Collections.Generic.List[string]

    function Add-Destino([string]$pasta) {
        $cheio = $ExecutionContext.SessionState.Path.GetUnresolvedProviderPathFromPSPath($pasta).TrimEnd('\', '/')
        if (-not $destinos.Contains($cheio)) { $destinos.Add($cheio) }
    }

    function Find-Agentes {
        $achou = New-Object System.Collections.Generic.List[string]
        if (Test-Path -LiteralPath (Join-Path $HOME ".claude")) {
            Add-Destino ([IO.Path]::Combine($HOME, ".claude", "skills")); $achou.Add("Claude Code")
        }
        if ((Test-Path -LiteralPath (Join-Path $HOME ".agents")) -or (Test-Path -LiteralPath (Join-Path $HOME ".codex")) -or
            (Test-Path -LiteralPath ([IO.Path]::Combine($HOME, ".config", "opencode")))) {
            Add-Destino ([IO.Path]::Combine($HOME, ".agents", "skills")); $achou.Add("Codex/OpenCode")
        }
        if (Test-Path -LiteralPath (Join-Path $HOME ".hermes")) {
            Add-Destino ([IO.Path]::Combine($HOME, ".hermes", "skills")); $achou.Add("Hermes")
        }
        if (Test-Path -LiteralPath (Join-Path $HOME ".gemini")) {
            Add-Destino ([IO.Path]::Combine($HOME, ".gemini", "config", "skills")); $achou.Add("Antigravity")
        }
        if ($achou.Count -eq 0) {
            Write-Host "Não achei agente instalado. Vou instalar nas pastas padrão (Claude Code e Codex/OpenCode)."
            Add-Destino ([IO.Path]::Combine($HOME, ".claude", "skills"))
            Add-Destino ([IO.Path]::Combine($HOME, ".agents", "skills"))
        } else {
            Write-Host ("Agentes encontrados: " + ($achou -join ", ") + ".")
        }
    }

    function Get-Pacote {
        if ($Versao) { $ref = "refs/tags/$Versao"; $rotulo = $Versao } else { $ref = "refs/heads/main"; $rotulo = "main" }
        $url = "https://codeload.github.com/$repo/zip/$ref"
        if ($env:ICS_ORIGEM) { $url = $env:ICS_ORIGEM }
        $estado.Tmp = Join-Path ([IO.Path]::GetTempPath()) ("ics-instalar-" + [Guid]::NewGuid().ToString("N"))
        New-Item -ItemType Directory -Path $estado.Tmp | Out-Null
        $zip = Join-Path $estado.Tmp "ics.zip"
        Write-Host "Baixando a ICS ($repo, $rotulo)..."
        try {
            if ($url -match '^https?://') {
                try {
                    [Net.ServicePointManager]::SecurityProtocol = [Net.ServicePointManager]::SecurityProtocol -bor [Net.SecurityProtocolType]::Tls12
                } catch { }
                Invoke-WebRequest -Uri $url -OutFile $zip -UseBasicParsing
            } else {
                Copy-Item -LiteralPath $url -Destination $zip
            }
        } catch {
            throw "não consegui baixar $url. Confira a internet e a versão pedida."
        }
        $pacote = Join-Path $estado.Tmp "pacote"
        # Abre o .zip pelo .NET, que vem no Windows PowerShell 5.1 e no PowerShell 7.
        # O Expand-Archive fica de reserva: no 5.1 ele pode carregar o módulo errado e falhar.
        try {
            Add-Type -AssemblyName System.IO.Compression.FileSystem
            [IO.Compression.ZipFile]::ExtractToDirectory($zip, $pacote)
        } catch {
            $motivo = $_.Exception.Message
            try {
                Expand-Archive -LiteralPath $zip -DestinationPath $pacote -Force
            } catch {
                throw "o pacote baixado veio quebrado ($motivo). Tente de novo."
            }
        }
        foreach ($pasta in @(Get-ChildItem -LiteralPath $pacote -Directory)) {
            $candidata = [IO.Path]::Combine($pasta.FullName, "skills", $nome)
            if (Test-Path -LiteralPath (Join-Path $candidata "SKILL.md")) { return $candidata }
        }
        throw "o pacote baixado não tem a pasta skills/$nome."
    }

    function Move-Pasta([string]$de, [string]$para) {
        try {
            Move-Item -LiteralPath $de -Destination $para
        } catch {
            # Move-Item não leva pastas de um disco para outro (C: para D:): copia e apaga.
            Copy-Item -LiteralPath $de -Destination $para -Recurse
            Remove-Item -LiteralPath $de -Recurse -Force
        }
    }

    function Save-Anterior([string]$alvo) {
        if (-not $estado.Backup) {
            $base = [IO.Path]::Combine($HOME, ".ics-backup", (Get-Date -Format "yyyyMMdd-HHmmss"))
            $candidato = $base
            $i = 2
            while (Test-Path -LiteralPath $candidato) { $candidato = "$base-$i"; $i++ }
            $estado.Backup = $candidato
        }
        $estado.Guardadas = $estado.Guardadas + 1
        $pasta = Join-Path $estado.Backup ([string]$estado.Guardadas)
        New-Item -ItemType Directory -Path $pasta -Force | Out-Null
        Move-Pasta $alvo (Join-Path $pasta $nome)
        Set-Content -LiteralPath (Join-Path $pasta "veio-de.txt") -Value $alvo -Encoding UTF8
        Write-Host "  versão anterior guardada em $pasta"
    }

    function Install-Em([string]$pasta) {
        $fonte = $estado.Fonte
        $alvo = Join-Path $pasta $nome
        New-Item -ItemType Directory -Path $pasta -Force | Out-Null
        $novo = Join-Path $pasta (".$nome.novo." + $PID)
        if (Test-Path -LiteralPath $novo) { Remove-Item -LiteralPath $novo -Recurse -Force }
        New-Item -ItemType Directory -Path $novo | Out-Null
        Copy-Item -LiteralPath (Join-Path $fonte "SKILL.md") -Destination $novo
        foreach ($parte in @("scripts", "references", "assets")) {
            $origem = Join-Path $fonte $parte
            if (Test-Path -LiteralPath $origem) { Copy-Item -LiteralPath $origem -Destination $novo -Recurse }
        }
        $lixo = @(Get-ChildItem -LiteralPath $novo -Recurse -Force -Directory | Where-Object { $_.Name -eq "__pycache__" })
        foreach ($item in $lixo) { if (Test-Path -LiteralPath $item.FullName) { Remove-Item -LiteralPath $item.FullName -Recurse -Force } }
        $lixo = @(Get-ChildItem -LiteralPath $novo -Recurse -Force -File | Where-Object { $_.Name -eq ".DS_Store" -or $_.Extension -eq ".pyc" })
        foreach ($item in $lixo) { Remove-Item -LiteralPath $item.FullName -Force }
        if (Test-Path -LiteralPath $alvo) { Save-Anterior $alvo }
        Move-Item -LiteralPath $novo -Destination $alvo
        Write-Host "  instalada em $alvo"
    }

    function Test-Python {
        $ErrorActionPreference = "Continue"
        $teste = "import sys; sys.exit(0 if sys.version_info >= (3, 9) else 1)"
        $candidatos = @(
            @{ Nome = "py"; Args = @("-3", "-c", $teste) },
            @{ Nome = "python"; Args = @("-c", $teste) },
            @{ Nome = "python3"; Args = @("-c", $teste) }
        )
        foreach ($c in $candidatos) {
            # Sem Python, o atalho "python" do Windows só imprime um aviso e devolve erro quando recebe
            # argumentos (sem argumentos ele abriria a Microsoft Store). Por isso o teste sempre passa "-c".
            $cmd = Get-Command $c.Nome -CommandType Application -ErrorAction SilentlyContinue | Select-Object -First 1
            if (-not $cmd) { continue }
            try {
                & $cmd.Source @($c.Args) 2>$null | Out-Null
                if ($LASTEXITCODE -eq 0) { return }
            } catch { }
        }
        Write-Warning "não achei o Python 3.9 ou mais novo. A skill funciona sem ele, com a conferência feita à mão."
        Write-Warning "Para a conferência automática, instale o Python pelo python.org (marque 'Add python.exe to PATH')."
    }

    try {
        if ($Versao) {
            if ($Versao -notmatch '^v') { $Versao = "v$Versao" }
            if ($Versao -notmatch '^v\d+\.\d+\.\d+$') { throw "versão inválida: $Versao (use algo como v0.1.0)" }
        }
        foreach ($d in $Destino) { if ($d) { Add-Destino $d } }

        $local = $null
        if ($Aqui) { $local = [IO.Path]::Combine($Aqui, "skills", $nome) }
        if (-not $Versao -and $local -and (Test-Path -LiteralPath (Join-Path $local "SKILL.md"))) {
            $estado.Fonte = $local
            Write-Host "Usando a cópia local em $local"
        } else {
            $estado.Fonte = Get-Pacote
        }
        $skillMd = Join-Path $estado.Fonte "SKILL.md"
        if (-not (Select-String -LiteralPath $skillMd -Pattern "^name: $nome$" -Quiet)) {
            throw "o SKILL.md encontrado não é o da ICS."
        }

        if ($destinos.Count -eq 0) { Find-Agentes }
        foreach ($pasta in $destinos) { Install-Em $pasta }

        Test-Python

        Write-Host ""
        Write-Host "Pronto: IPD Code Security instalada."
        Write-Host "Próximos passos:"
        Write-Host "  1. Se o seu agente estava aberto, feche e abra de novo."
        Write-Host "  2. Abra o agente na pasta do seu projeto e peça: Revisa o meu projeto com a ICS"
        Write-Host "  3. No fim, abra o arquivo .ics\relatorio.html no navegador."
        Write-Host "Para atualizar depois, rode o mesmo comando de novo."
        return $true
    } catch {
        Write-Host ("Erro: " + $_.Exception.Message) -ForegroundColor Red
        return $false
    } finally {
        if ($estado.Tmp -and (Test-Path -LiteralPath $estado.Tmp)) {
            Remove-Item -LiteralPath $estado.Tmp -Recurse -Force -ErrorAction SilentlyContinue
        }
    }
}

# Pelo "irm | iex" não existe pasta do script: o instalador baixa o pacote.
$icsOk = Install-IpdCodeSecurity -Destino $Destino -Versao $Versao -Aqui $PSScriptRoot
# "exit" fecharia a janela de quem usou "irm | iex"; só sai com código de erro quando rodou como arquivo.
if (-not $icsOk -and $PSScriptRoot) { exit 1 }
