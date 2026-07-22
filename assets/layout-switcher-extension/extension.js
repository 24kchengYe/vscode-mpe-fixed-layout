const vscode = require("vscode");

const CONFIG_SECTION = "codexMarkdownPreview";
const CONFIG_KEY = "layout";

function currentLayout() {
  return vscode.workspace
    .getConfiguration(CONFIG_SECTION)
    .get(CONFIG_KEY, "horizontal");
}

async function applyLayout(layout) {
  await vscode.workspace
    .getConfiguration(CONFIG_SECTION)
    .update(CONFIG_KEY, layout, vscode.ConfigurationTarget.Global);
  await vscode.commands.executeCommand("vscode.setEditorLayout", {
    orientation: layout === "vertical" ? 1 : 0,
    groups: [{ size: 0.28 }, { size: 0.72 }],
  });
}

function activate(context) {
  const status = vscode.window.createStatusBarItem(
    vscode.StatusBarAlignment.Right,
    100,
  );
  status.name = "Markdown 预览布局";
  status.command = "codexMarkdownPreview.toggleLayout";

  const refreshStatus = () => {
    const layout = currentLayout();
    status.text = `$(layout) MD：${layout === "vertical" ? "上下" : "左右"}`;
    status.tooltip = `Markdown 预览当前为${layout === "vertical" ? "上下" : "左右"}分栏；点击切换`;
  };

  context.subscriptions.push(
    vscode.commands.registerCommand(
      "codexMarkdownPreview.horizontal",
      async () => {
        await applyLayout("horizontal");
        refreshStatus();
      },
    ),
    vscode.commands.registerCommand(
      "codexMarkdownPreview.vertical",
      async () => {
        await applyLayout("vertical");
        refreshStatus();
      },
    ),
    vscode.commands.registerCommand(
      "codexMarkdownPreview.toggleLayout",
      async () => {
        await applyLayout(
          currentLayout() === "vertical" ? "horizontal" : "vertical",
        );
        refreshStatus();
      },
    ),
    vscode.workspace.onDidChangeConfiguration((event) => {
      if (event.affectsConfiguration(`${CONFIG_SECTION}.${CONFIG_KEY}`)) {
        refreshStatus();
      }
    }),
    status,
  );

  refreshStatus();
  status.show();
}

function deactivate() {}

module.exports = { activate, deactivate };
