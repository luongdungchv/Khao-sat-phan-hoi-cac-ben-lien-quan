// Chuyển HTML sang PDF và ghép trang theo manifest do khaosat.py sinh ra.
//
//   node render_pdf.js <manifest.json>
//
// manifest = { "jobs": [ { "output": "<đường dẫn PDF>",
//                          "parts": [ { "html": "<file.html>" } | { "pdf": "<file.pdf>" } ] } ] }
// Mỗi job in một dòng "OK\t<output>" hoặc "LOI\t<output>\t<thông báo>".

const fs = require('fs');
const path = require('path');
const { pathToFileURL } = require('url');
const puppeteer = require('puppeteer');
const { PDFDocument } = require('pdf-lib');

async function main() {
    const manifestPath = process.argv[2];
    if (!manifestPath) {
        console.error('Cách dùng: node render_pdf.js <manifest.json>');
        process.exit(2);
    }
    const manifest = JSON.parse(fs.readFileSync(manifestPath, 'utf8'));
    const browser = await puppeteer.launch();
    const page = await browser.newPage();
    const cache = new Map(); // đường dẫn -> bytes PDF, cho các phần dùng chung (mẫu phiếu)
    let soLoi = 0;

    async function bytesCua(part) {
        const key = part.html || part.pdf;
        if (cache.has(key)) return cache.get(key);
        let bytes;
        if (part.pdf) {
            bytes = fs.readFileSync(part.pdf);
        } else {
            await page.goto(pathToFileURL(part.html).href, { waitUntil: 'load', timeout: 120000 });
            bytes = await page.pdf({ printBackground: true, preferCSSPageSize: true, timeout: 120000 });
        }
        if (part.shared) cache.set(key, bytes);
        return bytes;
    }

    try {
        for (const job of manifest.jobs) {
            try {
                const out = await PDFDocument.create();
                for (const part of job.parts) {
                    const src = await PDFDocument.load(await bytesCua(part));
                    const pages = await out.copyPages(src, src.getPageIndices());
                    pages.forEach((p) => out.addPage(p));
                }
                fs.mkdirSync(path.dirname(job.output), { recursive: true });
                fs.writeFileSync(job.output, await out.save());
                console.log(`OK\t${job.output}`);
            } catch (err) {
                soLoi += 1;
                console.log(`LOI\t${job.output}\t${String(err && err.message || err).replace(/\s+/g, ' ')}`);
            }
        }
    } finally {
        await browser.close();
    }
    process.exit(soLoi ? 1 : 0);
}

main().catch((err) => {
    console.error(err);
    process.exit(1);
});
