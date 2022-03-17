/**
 * Collects version info to be displayed or by front-end
 *
 * This is currently triggered in postinstall (so will run at the end of `yarn
 * install`)
 * Adapted from: https://medium.com/@amcdnl/version-stamping-your-app-with-the-angular-cli-d563284bb94d
 */
import { gitDescribeSync, GitInfo } from 'git-describe';
import * as _package from './package.json';
import { resolve, relative } from 'path';
import { writeFileSync } from 'fs-extra';

const gitInfo : GitInfo & {version?: string} = gitDescribeSync({
    dirtySemver: false
});

gitInfo.version = _package.version;

const file = resolve(__dirname, 'src', 'environments', 'version.ts');
writeFileSync(file,
`// IMPORTANT: THIS FILE IS AUTO GENERATED! DO NOT MANUALLY EDIT OR CHECKIN!
/* tslint:disable */
export const VERSION = ${JSON.stringify(gitInfo, null, 4)};
/* tslint:enable */
`, { encoding: 'utf-8' });

console.log(`Wrote version info ${gitInfo.raw} to ${relative(resolve(__dirname, '..'), file)}`);
