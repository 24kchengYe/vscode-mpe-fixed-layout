#!/usr/bin/env python3
"""Install the fixed Markdown Preview Enhanced two-group layout patch."""

from __future__ import annotations

import argparse
import os
import platform
import re
import shutil
import subprocess
import tempfile
import zipfile
from pathlib import Path


MARKER = "Failed to restore Markdown preview layout"
LAYOUT_ORIENTATION = 'ps.workspace.getConfiguration("codexMarkdownPreview").get("layout","horizontal")==="vertical"?1:0'


def settings_path() -> Path:
    system = platform.system()
    if system == "Darwin":
        return Path.home() / "Library/Application Support/Code/User/settings.json"
    if system == "Windows":
        appdata = os.environ.get("APPDATA")
        if not appdata:
            raise RuntimeError("APPDATA is not set")
        return Path(appdata) / "Code/User/settings.json"
    return Path.home() / ".config/Code/User/settings.json"


def version_key(path: Path) -> tuple[int, ...]:
    match = re.search(r"markdown-preview-enhanced-([0-9.]+)", str(path))
    return tuple(int(part) for part in match.group(1).split(".")) if match else ()


def extension_path() -> Path:
    candidates = list(
        (Path.home() / ".vscode/extensions").glob(
            "shd101wyy.markdown-preview-enhanced-*/out/native/extension.js"
        )
    )
    if not candidates:
        raise FileNotFoundError(
            "Markdown Preview Enhanced is not installed under ~/.vscode/extensions"
        )
    return sorted(candidates, key=version_key)[-1]


def replace_once(text: str, old: str, new: str, label: str) -> str:
    count = text.count(old)
    if count != 1:
        raise RuntimeError(f"Patch anchor {label!r} matched {count} times; expected 1")
    return text.replace(old, new, 1)


def patch_extension(text: str, orientation: int = 0) -> str:
    if orientation not in (0, 1):
        raise ValueError("orientation must be 0 (horizontal) or 1 (vertical)")
    if MARKER in text:
        text = re.sub(
            r'("vscode\.setEditorLayout"\s*,\s*\{\s*orientation\s*:\s*)[01](\s*,\s*groups\s*:\s*\[\s*\{\s*size\s*:\s*0?\.28\s*\}\s*,\s*\{\s*size\s*:\s*0?\.72\s*\}\s*\]\s*,?\s*\})',
            rf'\g<1>{LAYOUT_ORIENTATION}\g<2>',
            text,
            count=1,
        )
        old_focusless_layout = 'o.reveal(o.viewColumn??i,!1),await new Promise(h=>setTimeout(h,250)),await ps.commands.executeCommand("workbench.action.lockEditorGroup")'
        focused_layout = 'o.reveal(o.viewColumn??i,!1),await new Promise(h=>setTimeout(h,250)),await ps.commands.executeCommand("workbench.action.focusSecondEditorGroup"),await ps.commands.executeCommand("workbench.action.lockEditorGroup")'
        text = text.replace(old_focusless_layout, focused_layout, 1)
        old_relative_resize = 'for(let h=0;h<3;h++)await ps.commands.executeCommand("workbench.action.increaseViewWidth");await ps.window.showTextDocument(t,{viewColumn:codexSourceViewColumn,preserveFocus:!1,preview:!0})'
        explicit_layout = f'await ps.window.showTextDocument(t,{{viewColumn:codexSourceViewColumn,preserveFocus:!1,preview:!0}}),await new Promise(h=>setTimeout(h,100)),await ps.commands.executeCommand("vscode.setEditorLayout",{{orientation:{LAYOUT_ORIENTATION},groups:[{{size:.28}},{{size:.72}}]}})'
        text = text.replace(old_relative_resize, explicit_layout, 1)
        old_layout = 'await ps.commands.executeCommand("workbench.action.lockEditorGroup"),await ps.window.showTextDocument(t,{viewColumn:codexSourceViewColumn,preserveFocus:!1,preview:!0}),await new Promise(h=>setTimeout(h,150));for(let h=0;h<3;h++)await ps.commands.executeCommand("workbench.action.decreaseViewWidth")'
        new_layout = f'await ps.commands.executeCommand("workbench.action.lockEditorGroup"),await ps.window.showTextDocument(t,{{viewColumn:codexSourceViewColumn,preserveFocus:!1,preview:!0}}),await new Promise(h=>setTimeout(h,100)),await ps.commands.executeCommand("vscode.setEditorLayout",{{orientation:{LAYOUT_ORIENTATION},groups:[{{size:.28}},{{size:.72}}]}})'
        if old_layout in text:
            text = text.replace(old_layout, new_layout, 1)
        text = text.replace(
            "codexSourceViewColumn=ps.window.visibleTextEditors.find(h=>h.document.uri.fsPath===A.fsPath)?.viewColumn",
            "codexSourceViewColumn=ps.ViewColumn.One",
            1,
        )
        text = text.replace(
            "codexCreatedSinglePreviewPanel&&codexSourceViewColumn&&setTimeout",
            "s===Wp.SinglePreview&&setTimeout",
            1,
        )
        old_every_switch = 's===Wp.SinglePreview&&setTimeout(async()=>{if(ks.singlePreviewPanel!==o)return;try{o.reveal(o.viewColumn??i,!1),await new Promise(h=>setTimeout(h,250)),await ps.commands.executeCommand("workbench.action.lockEditorGroup");for(let h=0;h<3;h++)await ps.commands.executeCommand("workbench.action.increaseViewWidth");await ps.window.showTextDocument(t,{viewColumn:codexSourceViewColumn,preserveFocus:!1,preview:!0})}catch(h){console.error("Failed to restore Markdown preview layout",h)}},250)'
        guarded_every_switch = f's===Wp.SinglePreview&&!this.codexLayoutApplying&&(this.codexLayoutApplying=!0,setTimeout(async()=>{{try{{if(ks.singlePreviewPanel!==o)return;o.reveal(o.viewColumn??i,!1),await new Promise(h=>setTimeout(h,250)),await ps.commands.executeCommand("workbench.action.focusSecondEditorGroup"),await ps.commands.executeCommand("workbench.action.lockEditorGroup"),await ps.window.showTextDocument(t,{{viewColumn:codexSourceViewColumn,preserveFocus:!1,preview:!0}}),await new Promise(h=>setTimeout(h,100)),await ps.commands.executeCommand("vscode.setEditorLayout",{{orientation:{LAYOUT_ORIENTATION},groups:[{{size:.28}},{{size:.72}}]}})}}catch(h){{console.error("Failed to restore Markdown preview layout",h)}}finally{{setTimeout(()=>{{this.codexLayoutApplying=!1}},500)}}}},250))'
        text = text.replace(old_every_switch, guarded_every_switch, 1)
        if (
            '"vscode.setEditorLayout"' in text
            and '"codexMarkdownPreview"' in text
            and '"workbench.action.focusSecondEditorGroup"' in text
            and re.search(
                r"codexSourceViewColumn\s*=\s*ps\.ViewColumn\.One", text
            )
            and "codexLayoutApplying" in text
        ):
            return text
        raise RuntimeError("An unknown version of the fixed-layout patch is present")
    text = replace_once(
        text,
        "async initPreview({sourceUri:A,document:t,webviewPanel:r,cursorLine:n,viewOptions:i,inputStringOverride:a}){let s=m8(),o,u=this.getPreviews(A);",
        "async initPreview({sourceUri:A,document:t,webviewPanel:r,cursorLine:n,viewOptions:i,inputStringOverride:a}){let s=m8(),o,u=this.getPreviews(A),codexSourceViewColumn=ps.ViewColumn.One,codexCreatedSinglePreviewPanel=!1;",
        "init-preview",
    )
    text = replace_once(
        text,
        "return ks.singlePreviewPanel=null,ks.singlePreviewPanelSourceUriTarget=null,B.dispose(),await this.initPreview({sourceUri:A,document:t,viewOptions:i,cursorLine:n,inputStringOverride:a})",
        "return ks.singlePreviewPanel=null,ks.singlePreviewPanelSourceUriTarget=null,await this.initPreview({sourceUri:A,document:t,webviewPanel:B,viewOptions:i,cursorLine:n,inputStringOverride:a})",
        "reuse-cross-folder-panel",
    )
    text = replace_once(
        text,
        ':o=ps.window.createWebviewPanel("markdown-preview-enhanced",`Preview ${Yv.basename(A.fsPath)}`,i,{enableFindWidget:!0,localResourceRoots:E,enableScripts:!0,retainContextWhenHidden:!0}),o.iconPath=',
        ':(codexCreatedSinglePreviewPanel=s===Wp.SinglePreview,o=ps.window.createWebviewPanel("markdown-preview-enhanced",`Preview ${Yv.basename(A.fsPath)}`,i,{enableFindWidget:!0,localResourceRoots:E,enableScripts:!0,retainContextWhenHidden:!0})),o.iconPath=',
        "track-new-panel",
    )
    text = replace_once(
        text,
        "o.onDidDispose(()=>{ks.singlePreviewLocked=!1,this.destroyPreview(A),this.destroyEngine(A),this.initializedPreviews.delete(o)}",
        "o.onDidDispose(()=>{ks.singlePreviewLocked=!1,(m8()!==Wp.SinglePreview||ks.singlePreviewPanel===o)&&this.destroyPreview(A),this.destroyEngine(A),this.initializedPreviews.delete(o)}",
        "safe-dispose",
    )
    text = replace_once(
        text,
        "}catch(h){ps.window.showErrorMessage(String(h)),console.error(h)}}closeAllPreviews(A){",
        f'}}catch(h){{ps.window.showErrorMessage(String(h)),console.error(h)}}s===Wp.SinglePreview&&!this.codexLayoutApplying&&(this.codexLayoutApplying=!0,setTimeout(async()=>{{try{{if(ks.singlePreviewPanel!==o)return;o.reveal(o.viewColumn??i,!1),await new Promise(h=>setTimeout(h,250)),await ps.commands.executeCommand("workbench.action.focusSecondEditorGroup"),await ps.commands.executeCommand("workbench.action.lockEditorGroup"),await ps.window.showTextDocument(t,{{viewColumn:codexSourceViewColumn,preserveFocus:!1,preview:!0}}),await new Promise(h=>setTimeout(h,100)),await ps.commands.executeCommand("vscode.setEditorLayout",{{orientation:{LAYOUT_ORIENTATION},groups:[{{size:.28}},{{size:.72}}]}})}}catch(h){{console.error("Failed to restore Markdown preview layout",h)}}finally{{setTimeout(()=>{{this.codexLayoutApplying=!1}},500)}}}},250))}}closeAllPreviews(A){{',
        "auto-lock-and-resize",
    )
    return text


SETTINGS = {
    "markdown-preview-enhanced.previewMode": '"Single Preview"',
    "markdown-preview-enhanced.automaticallyShowPreviewOfMarkdownBeingEdited": "true",
    "workbench.editor.doubleClickTabToToggleEditorGroupSizes": '"off"',
}


def patch_settings(text: str, layout: str = "horizontal") -> str:
    if not text.strip():
        text = "{}\n"
    values = dict(SETTINGS)
    values["codexMarkdownPreview.layout"] = f'"{layout}"'
    for key, value in values.items():
        pattern = re.compile(
            rf'("{re.escape(key)}"\s*:\s*)("(?:\\.|[^"\\])*"|true|false|null|-?\d+(?:\.\d+)?)'
        )
        if pattern.search(text):
            text = pattern.sub(lambda match: match.group(1) + value, text, count=1)
            continue
        closing = text.rfind("}")
        if closing < 0:
            raise RuntimeError("settings.json has no closing object brace")
        prefix = text[:closing].rstrip()
        separator = "" if prefix.endswith(("{", ",")) else ","
        text = prefix + separator + f'\n  "{key}": {value}\n' + text[closing:]
    return text


def check_javascript(text: str) -> None:
    node = shutil.which("node")
    if not node:
        print("[WARN] node was not found; skipped JavaScript syntax validation")
        return
    with tempfile.NamedTemporaryFile("w", suffix=".js", encoding="utf-8") as handle:
        handle.write(text)
        handle.flush()
        result = subprocess.run(
            [node, "--check", handle.name], capture_output=True, text=True
        )
    if result.returncode:
        raise RuntimeError(result.stderr.strip() or "node --check failed")


def write_with_backup(path: Path, text: str, dry_run: bool) -> None:
    if dry_run:
        print(f"[DRY-RUN] Would update {path}")
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists():
        backup = path.with_name(path.name + ".vscode-mpe-fixed-layout.bak")
        if not backup.exists():
            shutil.copy2(path, backup)
            print(f"[OK] Backup: {backup}")
    path.write_text(text, encoding="utf-8")
    print(f"[OK] Updated: {path}")


def install_layout_switcher(dry_run: bool) -> None:
    source = Path(__file__).resolve().parent.parent / "assets/layout-switcher-extension"
    required = (
        "[Content_Types].xml",
        "extension.vsixmanifest",
        "package.json",
        "extension.js",
    )
    missing = [name for name in required if not (source / name).exists()]
    if missing:
        raise FileNotFoundError(f"Layout switcher assets are missing: {missing}")
    if dry_run:
        print("[DRY-RUN] Would install the Markdown preview layout switcher")
        return
    code = shutil.which("code")
    if not code:
        print("[WARN] VS Code CLI was not found; skipped the UI layout switcher")
        return
    with tempfile.NamedTemporaryFile(suffix=".vsix", delete=False) as handle:
        vsix = Path(handle.name)
    try:
        with zipfile.ZipFile(vsix, "w", zipfile.ZIP_DEFLATED) as archive:
            archive.write(source / "[Content_Types].xml", "[Content_Types].xml")
            archive.write(
                source / "extension.vsixmanifest", "extension.vsixmanifest"
            )
            archive.write(source / "package.json", "extension/package.json")
            archive.write(source / "extension.js", "extension/extension.js")
        result = subprocess.run(
            [code, "--install-extension", str(vsix), "--force"],
            capture_output=True,
            text=True,
        )
        if result.returncode:
            raise RuntimeError(result.stderr.strip() or result.stdout.strip())
        print("[OK] Installed the Markdown preview layout switcher")
    finally:
        vsix.unlink(missing_ok=True)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--extension", type=Path, help="Path to MPE extension.js")
    parser.add_argument("--settings", type=Path, help="Path to VS Code settings.json")
    parser.add_argument(
        "--layout",
        choices=("horizontal", "vertical"),
        default="horizontal",
        help="Place preview to the right (horizontal) or below (vertical)",
    )
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument(
        "--skip-ui",
        action="store_true",
        help="Do not install the status-bar and Command Palette switcher",
    )
    args = parser.parse_args()

    ext = args.extension or extension_path()
    settings = args.settings or settings_path()
    original_ext = ext.read_text(encoding="utf-8")
    orientation = 1 if args.layout == "vertical" else 0
    patched_ext = patch_extension(original_ext, orientation)
    check_javascript(patched_ext)
    original_settings = settings.read_text(encoding="utf-8") if settings.exists() else "{}\n"
    patched_settings = patch_settings(original_settings, args.layout)

    if patched_ext == original_ext:
        print(f"[OK] Extension patch already present: {ext}")
    else:
        write_with_backup(ext, patched_ext, args.dry_run)
    if patched_settings == original_settings:
        print(f"[OK] VS Code settings already configured: {settings}")
    else:
        write_with_backup(settings, patched_settings, args.dry_run)
    if not args.skip_ui:
        install_layout_switcher(args.dry_run)
    print("[DONE] Reload the VS Code window, then open any Markdown preview once.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
