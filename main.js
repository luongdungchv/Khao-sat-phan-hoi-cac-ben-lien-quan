// generate_pdfs.js
const puppeteer = require('puppeteer');
const fs = require('fs');
const path = require('path');
const { PDFDocument } = require('pdf-lib'); // Import pdf-lib for merging
const fsPromises = require('fs').promises; // Import fs promises

const recordsHtmlFolder = './records_html'; // Path to your input HTML folder
const pdfOutputFolder = './pdf_records'; // Path for the output PDFs
const additionalPdfPath = './additional/3374_Mauphieu_GVCN_TruongChuyen.pdf'; // Path to the common additional PDF file
const logFilePath = path.join(pdfOutputFolder, 'generated_pdfs.txt'); // Define the log file path

async function generatePDFs() {
    // Ensure the input folder exists
    if (!fs.existsSync(recordsHtmlFolder)) {
        console.error(`Records HTML folder '${recordsHtmlFolder}' does not exist.`);
        return;
    }

    // Ensure the additional PDF file exists
    if (!fs.existsSync(additionalPdfPath)) {
        console.error(`Additional PDF file '${additionalPdfPath}' does not exist.`);
        return;
    }

    // Ensure the PDF output folder exists, create it if it doesn't
    if (!fs.existsSync(pdfOutputFolder)) {
        fs.mkdirSync(pdfOutputFolder, { recursive: true });
        console.log(`Created output folder: ${pdfOutputFolder}`);
    }

    // Initialize the log file
    await fsPromises.writeFile(logFilePath, ''); // Clear or create the log file

    // Read all files in the records_html folder
    const files = fs.readdirSync(recordsHtmlFolder);

    // Group HTML files by lecturer name (assuming they follow the pattern: sanitized_name.html and sanitized_name_comparison.html)
    const htmlFiles = files.filter(file => path.extname(file).toLowerCase() === '.html');
    const lecturerMap = new Map();

    for (const file of htmlFiles) {
        const baseName = path.basename(file, '.html');
        // Determine if it's a summary or comparison file based on the suffix
        const isComparison = baseName.endsWith('_comparison');
        const lecturerKey = isComparison ? baseName.slice(0, -'_comparison'.length) : baseName;

         if (!lecturerMap.has(lecturerKey)) {
             lecturerMap.set(lecturerKey, { summary: null, comparison: null });
         }

         if (isComparison) {
             lecturerMap.get(lecturerKey).comparison = file;
         } else {
             lecturerMap.get(lecturerKey).summary = file;
         }
    }

    // Launch a single browser instance for efficiency
    const browser = await puppeteer.launch();

    try {
        for (const [lecturerKey, files] of lecturerMap) {
            const summaryHtmlFile = files.summary;
            const comparisonHtmlFile = files.comparison;

            // Check if both files exist for this lecturer
            if (summaryHtmlFile && comparisonHtmlFile) {
                const summaryHtmlPath = path.join(recordsHtmlFolder, summaryHtmlFile);
                const comparisonHtmlPath = path.join(recordsHtmlFolder, comparisonHtmlFile);
                // Use the summary file's base name for the PDF
                const pdfPath = path.join(pdfOutputFolder, `${lecturerKey}.pdf`);

                console.log(`Processing: ${lecturerKey} (${summaryHtmlFile}, ${comparisonHtmlFile})`);

                // Create a new page
                const page = await browser.newPage();

                // Read the HTML content for the summary
                const summaryHtmlContent = fs.readFileSync(summaryHtmlPath, 'utf8');
                // Set content with a higher timeout
                await page.setContent(summaryHtmlContent, { waitUntil: 'load', timeout: 60000 }); // Increased timeout to 60 seconds

                // Generate the PDF with landscape orientation and A4 format for the first page (summary)
                // Set timeout for pdf generation as well
                await page.pdf({
                    path: pdfPath, // Save to the new folder
                    format: 'A4',
                    landscape: true, // Landscape for the summary table
                    printBackground: true,
                    margin: {
                        top: '0.5cm',
                        bottom: '0.5cm',
                        left: '0.5cm',
                        right: '0.5cm'
                    },
                    timeout: 60000 // Increased timeout for PDF generation
                });

                // Read the HTML content for the comparison
                const comparisonHtmlContent = fs.readFileSync(comparisonHtmlPath, 'utf8');
                // Set content for comparison with a higher timeout
                await page.setContent(comparisonHtmlContent, { waitUntil: 'load', timeout: 60000 }); // Increased timeout

                // Add the comparison page as a second page to the existing PDF buffer
                const tempComparisonPdfPath = path.join(pdfOutputFolder, `${lecturerKey}_temp_comparison.pdf`);
                // Set timeout for the second PDF generation
                await page.pdf({
                    path: tempComparisonPdfPath,
                    format: 'A4',
                    landscape: true, // Assuming the comparison chart HTML is set for landscape A4 printing
                    printBackground: true,
                    margin: {
                        top: '0.5cm',
                        bottom: '0.5cm',
                        left: '0.5cm',
                        right: '0.5cm'
                    },
                    timeout: 60000 // Increased timeout
                });

                // Now merge the two PDFs (summary + comparison) using pdf-lib
                // Read the first PDF (summary)
                const summaryPdfBytes = await fsPromises.readFile(pdfPath);
                const summaryPdfDoc = await PDFDocument.load(summaryPdfBytes);

                // Read the second PDF (comparison)
                const comparisonPdfBytes = await fsPromises.readFile(tempComparisonPdfPath);
                const comparisonPdfDoc = await PDFDocument.load(comparisonPdfBytes);

                // Create a new PDF document for the combined summary+comparison
                const combinedPdfDoc = await PDFDocument.create();

                // Copy pages from the summary PDF
                const summaryCopiedPages = await combinedPdfDoc.copyPages(summaryPdfDoc, summaryPdfDoc.getPageIndices());
                summaryCopiedPages.forEach((page) => combinedPdfDoc.addPage(page));

                // Copy pages from the comparison PDF
                const comparisonCopiedPages = await combinedPdfDoc.copyPages(comparisonPdfDoc, comparisonPdfDoc.getPageIndices());
                comparisonCopiedPages.forEach((page) => combinedPdfDoc.addPage(page));

                // Save the intermediate combined PDF to a temporary file
                const tempCombinedPdfPath = path.join(pdfOutputFolder, `${lecturerKey}_temp_combined.pdf`);
                const combinedPdfBytes = await combinedPdfDoc.save();
                await fsPromises.writeFile(tempCombinedPdfPath, combinedPdfBytes);

                // Now, merge the temporary combined PDF with the additional PDF
                const additionalPdfBytes = await fsPromises.readFile(additionalPdfPath);
                const additionalPdfDoc = await PDFDocument.load(additionalPdfBytes);

                // Load the temporary combined PDF
                const tempCombinedPdfBytes = await fsPromises.readFile(tempCombinedPdfPath);
                const tempCombinedPdfDoc = await PDFDocument.load(tempCombinedPdfBytes);

                // Create the final PDF document
                const finalPdfDoc = await PDFDocument.create();

                // Copy pages from the temporary combined PDF (summary + comparison)
                const tempCombinedCopiedPages = await finalPdfDoc.copyPages(tempCombinedPdfDoc, tempCombinedPdfDoc.getPageIndices());
                tempCombinedCopiedPages.forEach((page) => finalPdfDoc.addPage(page));

                // Copy pages from the additional PDF
                const additionalCopiedPages = await finalPdfDoc.copyPages(additionalPdfDoc, additionalPdfDoc.getPageIndices());
                additionalCopiedPages.forEach((page) => finalPdfDoc.addPage(page));

                // Save the final merged PDF to the desired output path
                const finalPdfBytes = await finalPdfDoc.save();
                await fsPromises.writeFile(pdfPath, finalPdfBytes); // Overwrite the original 2-page PDF

                // --- Log the successful generation ---
                const pdfFilename = path.basename(pdfPath); // Get just the filename
                await fsPromises.appendFile(logFilePath, pdfFilename + '\n'); // Append filename and newline

                // Delete the temporary files
                await fsPromises.unlink(tempComparisonPdfPath);
                await fsPromises.unlink(tempCombinedPdfPath);

                console.log(`  - Final combined PDF (with additional page) created: ${pdfPath}`);

                // Close the page to free up resources
                await page.close();
            } else {
                console.log(`  - Skipping ${lecturerKey}: Missing summary (${!summaryHtmlFile}) or comparison (${!comparisonHtmlFile}) file.`);
            }
        }
    } catch (error) {
        console.error('Error during PDF generation or merging:', error);
    } finally {
        // Close the browser when done
        await browser.close();
    }
}

generatePDFs();