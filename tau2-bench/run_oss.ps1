param([Parameter(Mandatory = $true)][ValidateSet('en', 'bn')][string]$Lang)
$ErrorActionPreference = 'Continue'
$env:PYTHONUTF8 = '1'
$env:PYTHONIOENCODING = 'utf-8'
Set-Location $PSScriptRoot
$Model = 'openai/gpt-oss:20b'
$Log = Join-Path $PSScriptRoot "scratch_oss_$Lang.log"
Set-Content -Path $Log -Value '' -Encoding utf8

function Log([string]$Message) {
    Add-Content -Path $Log -Value $Message -Encoding utf8
    Write-Output $Message
}

function Run-Set([string]$Domain, [string]$TaskFile, [int]$N, [string]$Save, [string[]]$Extra) {
    $src = Join-Path $PSScriptRoot "data\tau2\domains\$Domain\tasks.json"
    $bak = Join-Path $PSScriptRoot "data\tau2\domains\$Domain\tasks.ossrun.bak"
    if ($TaskFile -ne '-') {
        $tf = Join-Path $PSScriptRoot "data\tau2\domains\$Domain\$TaskFile"
        if (-not (Test-Path $tf)) { Log "!! missing $tf"; return }
        Copy-Item $src $bak -Force
        Copy-Item $tf $src -Force
    }
    Log ">>> $(Get-Date -Format HH:mm:ss) OSS/$Lang $Domain file=$TaskFile N=$N -> $Save"
    & uv run tau2 run --domain $Domain --agent-llm $Model --user-llm $Model `
        --num-tasks $N --num-trials 1 --max-concurrency 2 --auto-resume --save-to $Save @Extra 2>&1 |
        Tee-Object -FilePath $Log -Append
    if ($TaskFile -ne '-') {
        Copy-Item $bak $src -Force
        Remove-Item $bak -Force
    }
    Log "<<< $(Get-Date -Format HH:mm:ss) DONE $Domain"
}

if ($Lang -eq 'bn') {
    & uv run python bn_levers.py on 2>&1 | Tee-Object -FilePath $Log -Append
    $f100 = 'tasks_bn.json'; $finc = 'tasks_inc_bn.json'; $fadd = 'tasks_add_bn.json'
} else {
    $f100 = '-'; $finc = 'tasks_inc.json'; $fadd = 'tasks_add.json'
}
$P = "oss_$Lang"
Run-Set airline $f100 25 "${P}100_airline" @()
Run-Set retail $f100 25 "${P}100_retail" @()
Run-Set telecom $f100 25 "${P}100_telecom" @()
Run-Set banking_knowledge $f100 15 "${P}100_banking" @('--retrieval-config', 'bm25')
Run-Set mock $f100 10 "${P}100_mock" @()
Run-Set airline $finc 25 "${P}_inc_airline" @()
Run-Set retail $finc 40 "${P}_inc_retail" @()
Run-Set telecom $finc 45 "${P}_inc_telecom" @()
Run-Set banking_knowledge $finc 40 "${P}_inc_banking" @('--retrieval-config', 'bm25')
Run-Set telecom $fadd 24 "${P}_add_telecom" @()
if ($Lang -eq 'bn') { & uv run python bn_levers.py off 2>&1 | Tee-Object -FilePath $Log -Append }
Log ">>> traces"
& uv run python make_traces.py "${P}100_airline" "${P}100_retail" "${P}100_telecom" "${P}100_banking" "${P}100_mock" `
    "${P}_inc_airline" "${P}_inc_retail" "${P}_inc_telecom" "${P}_inc_banking" "${P}_add_telecom" 2>&1 |
    Tee-Object -FilePath $Log -Append
Log ">>> OSS $Lang ALL DONE $(Get-Date -Format HH:mm:ss)"
