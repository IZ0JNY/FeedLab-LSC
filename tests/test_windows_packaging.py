"""Windows package: python.org's interpreters stay untouched (signed), so antivirus heuristics have nothing to
flag; the FeedLab icon comes from the shortcuts (same AppUserModelID as the process) and the window."""
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def test_no_modified_interpreter():
    build = (ROOT / "windows" / "build.ps1").read_text(encoding="utf-8")
    iss = (ROOT / "windows" / "feedlab.iss").read_text(encoding="utf-8-sig")
    assert "rcedit-x64.exe" not in build and "& $rcedit" not in build and 'Copy-Item "$build\\python\\pythonw.exe"' not in build
    for line in iss.splitlines():
        if line.startswith(("Name:", "Filename:")) and "Filename:" in line:
            assert "FeedLab.exe" not in line
    assert 'Type: files; Name: "{app}\\python\\FeedLab.exe"' in iss       # removed on upgrade from 0.4.10


def test_shortcuts_share_the_app_id():
    """Each shortcut carries the AppUserModelID of the program it starts (FeedLab or EMELab)."""
    from feedlab import desktop
    iss = (ROOT / "windows" / "feedlab.iss").read_text(encoding="utf-8-sig")
    shortcuts = [l for l in iss.splitlines() if l.startswith('Name: "{auto')]
    assert shortcuts
    for l in shortcuts:
        app = desktop.APPS["feedlab"]
        assert f'AppUserModelID: "{app["app_id"]}"' in l and app["ico"] in l



def test_checksums_published():
    wf = (ROOT / ".github" / "workflows" / "windows.yml").read_text()
    assert "SHA256SUMS.txt" in (ROOT / "windows" / "build.ps1").read_text(encoding="utf-8")
    assert "SHA256SUMS.txt" in wf and "Get-AuthenticodeSignature" in wf


def test_installer_does_not_download_openems():
    """openEMS is installed from inside the app (tab Full-wave openEMS), never by the setup."""
    iss = (ROOT / "windows" / "feedlab.iss").read_text(encoding="utf-8-sig")
    assert "openems" not in iss.lower()


def test_signing_is_optional():
    """SignPath signing runs only with its secret, never blocks the release, and checksums follow the signed file."""
    wf = (ROOT / ".github" / "workflows" / "windows.yml").read_text(encoding="utf-8")
    assert "signpath/github-action-submit-signing-request@v1" in wf
    assert "if: env.SIGNPATH_API_TOKEN != ''" in wf and "continue-on-error: true" in wf
    i_sign, i_sums, i_install = wf.index("Sign the installer"), wf.index("Use the signed installer"), \
        wf.index("Silent install")
    assert i_sign < i_sums < i_install
    assert (ROOT / "windows" / "signpath" / "artifact-configuration.xml").exists()
    assert "SignPath Foundation" in (ROOT / "docs" / "CODE_SIGNING.md").read_text(encoding="utf-8")


def test_existing_folder_is_reported_and_output_kept():
    """Installing over an existing FeedLab says so (IT/EN) and asks; only python\\ and app\\ are wiped, never output\\."""
    iss = (ROOT / "windows" / "feedlab.iss").read_text(encoding="utf-8-sig")
    assert "italian.AlreadyThere=" in iss and "english.AlreadyThere=" in iss
    assert "CustomMessage('AlreadyThere')" in iss and "function InitializeSetup" in iss and "wpReady" in iss
    assert "WizardSilent" in iss                      # silent installs/updates never stop on the question
    assert "{00404F43-465F-4BFB-8AF1-FDC0DAC38670}_is1" in iss and "AppId={{00404F43-465F-4BFB-8AF1-FDC0DAC38670}" in iss
    wiped = [l for l in iss.splitlines() if l.startswith("Type: filesandordirs")]
    assert wiped and all("output" not in l for l in wiped)


def test_own_identity_next_to_feedlab():
    """FeedLab LSCX installs next to FeedLab: another AppId, folder, registry key and taskbar id."""
    iss = (ROOT / "windows" / "feedlab.iss").read_text(encoding="utf-8-sig")
    assert "6E3F2A41-9B0C-4E5D-A7C2-2F1E0D5B8C47" not in iss          # FeedLab's AppId
    assert "DefaultDirName={localappdata}\Programs\FeedLab-LSCX" in iss and 'Subkey: "Software\FeedLab-LSC"' in iss
    assert 'AppUserModelID: "IZ0JNY.FeedLabLSC"' in iss and "OutputBaseFilename=FeedLab-LSCX-Setup-" in iss
