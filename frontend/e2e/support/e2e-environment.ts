import path from 'node:path';

export type ForgeE2EEnvironmentName = 'development' | 'isolated';

const DEVELOPMENT_FRONTEND_URL = 'http://localhost:4200';
const DEVELOPMENT_API_URL = 'http://127.0.0.1:8000';

const ISOLATED_FRONTEND_URL = 'http://127.0.0.1:18876';
const ISOLATED_API_URL = 'http://127.0.0.1:18875';

export interface ForgeE2EEnvironment {
  name: ForgeE2EEnvironmentName;
  frontendBaseURL: string;
  backendBaseURL: string;
  authStatePath: string;
  sessionsFilePath: string;
}

export function getE2EEnvironment(
  defaultName: ForgeE2EEnvironmentName = 'development',
): ForgeE2EEnvironment {
  const explicitBaseURL = process.env.FORGE_E2E_BASE_URL?.replace(/\/+$/, '');
  const requestedEnvironment = process.env.FORGE_E2E_ENV;

  const inferredEnvironment: ForgeE2EEnvironmentName =
    explicitBaseURL === ISOLATED_FRONTEND_URL
      ? 'isolated'
      : defaultName;

  const name = requestedEnvironment ?? inferredEnvironment;

  if (name !== 'development' && name !== 'isolated') {
    throw new Error(
      `Unsupported FORGE_E2E_ENV "${name}". ` +
      'Expected "development" or "isolated".',
    );
  }

  const configuration = name === 'development'
    ? {
        frontendBaseURL: DEVELOPMENT_FRONTEND_URL,
        backendBaseURL: DEVELOPMENT_API_URL,
        authFile: 'local-owner.json',
        sessionsFile: path.resolve(
          __dirname,
          '../../playwright/.auth/local-sessions.json',
        ),
      }
    : {
        frontendBaseURL: ISOLATED_FRONTEND_URL,
        backendBaseURL: ISOLATED_API_URL,
        authFile: 'isolated-owner.json',
        sessionsFile: path.resolve(
          __dirname,
          '../../../dist/test-runs/sessions.json',
        ),
      };

  if (
    explicitBaseURL &&
    new URL(explicitBaseURL).origin !==
      new URL(configuration.frontendBaseURL).origin
  ) {
    throw new Error(
      `FORGE_E2E_BASE_URL "${explicitBaseURL}" conflicts with ` +
      `FORGE_E2E_ENV "${name}". Expected ` +
      `"${configuration.frontendBaseURL}".`,
    );
  }

  return {
    name,
    frontendBaseURL: explicitBaseURL ?? configuration.frontendBaseURL,
    backendBaseURL: configuration.backendBaseURL,
    authStatePath: path.resolve(
      __dirname,
      '../../playwright/.auth',
      configuration.authFile,
    ),
    sessionsFilePath: process.env.FORGE_E2E_SESSIONS_FILE
      ? path.resolve(process.cwd(), process.env.FORGE_E2E_SESSIONS_FILE)
      : configuration.sessionsFile,
  };
}
