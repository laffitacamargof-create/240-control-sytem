const fs = require("node:fs/promises");
const path = require("node:path");
const sharp = require("sharp");
const pngToIco = require("png-to-ico");

async function main() {
  const source = path.resolve(__dirname, "../space/static/icon.svg");
  const target = path.resolve(__dirname, "icon.ico");
  const svg = await fs.readFile(source);
  const png = await sharp(svg, { density: 384 })
    .resize(256, 256, { fit: "contain" })
    .png()
    .toBuffer();
  const ico = await pngToIco([png]);
  await fs.writeFile(target, ico);
  const stat = await fs.stat(target);
  if (stat.size < 1024) throw new Error("Generated Windows icon is unexpectedly small.");
  process.stdout.write("Generated shared 256px lock-and-key icon.\n");
}

main().catch((error) => {
  process.stderr.write(error.stack || String(error));
  process.exit(1);
});
