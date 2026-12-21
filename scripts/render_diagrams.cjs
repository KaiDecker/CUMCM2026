const fs = require("fs");
const path = require("path");
const { pathToFileURL } = require("url");
const { chromium } = require("playwright");

const root = path.resolve(__dirname, "..");
const source = path.join(root, "diagrams", "source");
const output = path.join(root, "outputs", "diagrams");
const manifestPath = path.join(root, "diagrams", "manifest.json");
const manifest = JSON.parse(fs.readFileSync(manifestPath, "utf8"));

fs.mkdirSync(output, { recursive: true });

(async () => {
  const options = { headless: true };
  if (process.env.BROWSER_EXECUTABLE) {
    options.executablePath = process.env.BROWSER_EXECUTABLE;
  }
  const browser = await chromium.launch(options);

  for (const item of manifest.diagrams) {
    const page = await browser.newPage({
      viewport: { width: item.width, height: item.height },
      deviceScaleFactor: 2,
    });
    await page.goto(pathToFileURL(path.join(source, item.file)).href);
    await page.screenshot({ path: path.join(output, `${item.stem}.png`), fullPage: true });
    await page.pdf({
      path: path.join(output, `${item.stem}.pdf`),
      printBackground: true,
      width: `${item.width}px`,
      height: `${item.height}px`,
      margin: { top: "0", right: "0", bottom: "0", left: "0" },
    });
    await page.close();
  }

  await browser.close();
  console.log(`generated ${manifest.diagrams.length} diagram(s)`);
})().catch((error) => {
  console.error(error);
  process.exit(1);
});

