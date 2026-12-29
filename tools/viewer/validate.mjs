import fs from 'node:fs';
import validator from 'gltf-validator';
for (const file of process.argv.slice(2)) {
  const report = await validator.validateBytes(new Uint8Array(fs.readFileSync(file)));
  const {numErrors, numWarnings, messages} = report.issues;
  console.log(file, numErrors, "errors,", numWarnings, "warnings");
  if (numErrors || numWarnings) {
    console.log(messages.filter(m => m.severity < 2).slice(0,5));
    process.exitCode = 1;
  }
}
