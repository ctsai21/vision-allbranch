Vision frontend
===============

This project was generated with [Angular
CLI](https://github.com/angular/angular-cli) version 8.0.4 and uses the `yarn`
package manager.

Installation
------------

Before installation, you will need nodejs >= 10 (see instructions for installing current LTS) and `yarn`.

If you are on CentOS, yarn can be installed as follows:
```bash
curl --silent --location https://dl.yarnpkg.com/rpm/yarn.repo | sudo tee /etc/yum.repos.d/yarn.repo
sudo rpm --import https://dl.yarnpkg.com/rpm/pubkey.gpg
sudo yum install yarn
```

To install project dependencies, run the following:

```bash
yarn install
npm install -g @angular/cli
```

## Development server

Run `ng serve` for a dev server. Navigate to `http://localhost:4200/`. The app will automatically reload if you change any of the source files.

The `yarn serve` command also does the exact same thing.

### ERR_OSSL_EVP_UNSUPPORTED
If you get an `ERR_OSSL_EVP_UNSUPPORTED` error, you will need to run the
following before starting the dev server:

```bash
export NODE_OPTIONS=--openssl-legacy-provider
```

## Code scaffolding

Run `ng generate component component-name` to generate a new component. You can also use `ng generate directive|pipe|service|class|guard|interface|enum|module`.

## Build

Run `ng build` to build the project. The build artifacts will be stored in the `dist/` directory. Use the `--prod` flag for a production build.

## Running unit tests

Run `ng test` to execute the unit tests via [Karma](https://karma-runner.github.io).

## Running end-to-end tests

Run `ng e2e` to execute the end-to-end tests via [Protractor](http://www.protractortest.org/).

## Further help

To get more help on the Angular CLI use `ng help` or go check out the [Angular CLI README](https://github.com/angular/angular-cli/blob/master/README.md).
