param(
  [string]$TerraformDir = "infra/terraform",
  [string]$VarFile = ""
)

$ErrorActionPreference = "Stop"
$arguments = @("-chdir=$TerraformDir", "plan", "-detailed-exitcode", "-input=false", "-no-color")
if ($VarFile) {
  $arguments += "-var-file=$VarFile"
}

& terraform @arguments
$code = $LASTEXITCODE

switch ($code) {
  0 { Write-Host "NO_DRIFT"; exit 0 }
  2 { Write-Host "DRIFT_OR_CHANGE_DETECTED"; exit 2 }
  default { Write-Error "PLAN_ERROR exit_code=$code"; exit 1 }
}
