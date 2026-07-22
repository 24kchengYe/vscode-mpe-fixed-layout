---
name: vscode-mpe-fixed-layout
description: Configure and repair VS Code Markdown Preview Enhanced so Markdown source stays in a narrow unlocked left editor group and a single automatically updating preview stays in a wide locked right group. Use when switching Markdown files moves source into the preview group, swaps or resets column widths, recreates previews across folders, loses the preview-group lock after closing a tab, or when reproducing this setup on another computer.
---

# VS Code Markdown Preview Enhanced fixed layout

Install an idempotent local patch for Markdown Preview Enhanced 0.8.30. Preserve one Webview across folders; on every Markdown switch, lock and widen the preview group, return the source to the first group, and keep the source column narrow.

## Workflow

1. Confirm VS Code and `shd101wyy.markdown-preview-enhanced` are installed.
2. Run `python3 scripts/apply_fix.py`.
3. Reload the VS Code window. Do not merely disable scroll synchronization.
4. Open a Markdown source file and invoke Markdown Preview Enhanced once.
5. Test the failure path: focus or close the right preview, then click another Markdown file. Verify that:
   - the source opens on the left;
   - the right preview updates automatically;
   - the right editor group shows a lock icon;
   - the left column remains narrow and the right column remains wide.

The lock icon means the preview group is already locked. Do not click it; clicking it explicitly unlocks the group.

## Safety and compatibility

- The script backs up both modified files once and is safe to run repeatedly.
- Refuse to patch if any code anchor differs; do not guess against a newer bundle.
- The code anchors are validated for Markdown Preview Enhanced 0.8.30. For another version, inspect its `initPreview` implementation and update the script deliberately.
- An extension update or reinstall can overwrite the bundle. Run the skill again after updating.
- Never install or retain a layout-reset helper extension that calls `closeEditorsInGroup` or `evenEditorWidths` on startup.

For another machine, clone or copy this skill folder into `${CODEX_HOME:-$HOME/.codex}/skills/vscode-mpe-fixed-layout`, then invoke `$vscode-mpe-fixed-layout` or run its script directly.
