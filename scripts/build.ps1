# Copyright (C) 2026  alone-tree
#
# This program is free software: you can redistribute it and/or modify
# it under the terms of the GNU Affero General Public License as published by
# the Free Software Foundation, either version 3 of the License, or
# (at your option) any later version.
#
# This program is distributed in the hope that it will be useful,
# but WITHOUT ANY WARRANTY; without even the implied warranty of
# MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
# GNU Affero General Public License for more details.
#
# You should have received a copy of the GNU Affero General Public License
# along with this program.  If not, see <https://www.gnu.org/licenses/>.

$ErrorActionPreference = "Stop"

$projectRoot = (Resolve-Path -LiteralPath (Split-Path -Parent $PSScriptRoot)).Path
$python = Join-Path $projectRoot ".venv\Scripts\python.exe"
$dist = Join-Path $projectRoot "dist"
$stage = $null

Push-Location -LiteralPath $projectRoot
try {
  $version = & $python scripts/package_release.py version
  if ($LASTEXITCODE -ne 0 -or $version -notmatch '^\d+\.\d+\.\d+$') {
    throw "Could not determine a consistent TextDrop release version."
  }
  $releaseName = "TextDrop-v$version-windows"
  $sourceName = "TextDrop-v$version-source.zip"
  $sumName = "TextDrop-v$version-SHA256SUMS.txt"
  $sumPath = Join-Path $dist $sumName
  $releaseDir = Join-Path $dist $releaseName
  $zipPath = Join-Path $dist "$releaseName.zip"
  $sourceZipPath = Join-Path $dist $sourceName

  foreach ($outputPath in @($releaseDir, $zipPath, $sourceZipPath, $sumPath)) {
    if (Test-Path -LiteralPath $outputPath) {
      throw "Release output already exists: $outputPath. Bump the version before distributing another build."
    }
  }

  if (!(Test-Path -LiteralPath $dist)) {
    New-Item -ItemType Directory -Path $dist | Out-Null
  }
  $distItem = Get-Item -LiteralPath $dist
  if (!$distItem.PSIsContainer -or ($distItem.Attributes -band [IO.FileAttributes]::ReparsePoint)) {
    throw "The output path must be a regular directory inside the project: $dist"
  }
  $stageCandidate = Join-Path $distItem.FullName (".build-" + [guid]::NewGuid().ToString("N"))
  $stage = (New-Item -ItemType Directory -Path $stageCandidate).FullName
  $stagedRelease = Join-Path $stage $releaseName
  $snapshot = Join-Path $stage "source"
  & $python scripts/package_release.py snapshot $snapshot
  if ($LASTEXITCODE -ne 0) { throw "Staging the release source failed." }

  $packager = Join-Path $snapshot "scripts\package_release.py"
  $snapshotVersion = & $python $packager version
  if ($LASTEXITCODE -ne 0 -or $snapshotVersion -cne $version) { throw "Source version changed during staging." }
  & $python $packager freeze $stagedRelease
  if ($LASTEXITCODE -ne 0) { throw "PyInstaller failed." }

  & $python $packager archive $stagedRelease
  if ($LASTEXITCODE -ne 0) { throw "Packaging the application or sources failed." }

  $stagePrefix = (Resolve-Path -LiteralPath $stage).Path + [IO.Path]::DirectorySeparatorChar
  $resolvedRelease = (Resolve-Path -LiteralPath $stagedRelease).Path
  if (!$resolvedRelease.StartsWith($stagePrefix, [StringComparison]::OrdinalIgnoreCase)) {
    throw "Refusing to move a directory outside the build stage."
  }
  [IO.Directory]::Move($resolvedRelease, $releaseDir)
  Move-Item -LiteralPath (Join-Path $stage "$releaseName.zip") -Destination $zipPath
  Move-Item -LiteralPath (Join-Path $stage $sourceName) -Destination $sourceZipPath

  Move-Item -LiteralPath (Join-Path $stage $sumName) -Destination $sumPath
  Write-Host "Checksums: $sumPath"
  Write-Host "Build output: $(Join-Path $releaseDir 'TextDrop')"
  Write-Host "Portable zip: $zipPath"
  Write-Host "Source zip:   $sourceZipPath"
} finally {
  try {
    if ($stage -and (Test-Path -LiteralPath $stage -PathType Container)) {
      $stageItem = Get-Item -LiteralPath $stage
      $expectedRoot = (Resolve-Path -LiteralPath $dist).Path
      if ($stageItem.Parent.FullName -ieq $expectedRoot -and $stageItem.Name -match '^\.build-[a-f0-9]{32}$' `
          -and !($stageItem.Attributes -band [IO.FileAttributes]::ReparsePoint)) {
        Remove-Item -LiteralPath $stageItem.FullName -Recurse -Force
      }
    }
  } finally {
    Pop-Location
  }
}
