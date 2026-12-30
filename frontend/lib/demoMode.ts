// The public site runs without a backend: see lib/demoApi.ts and next.config.ts.
export const IS_DEMO = process.env.NEXT_PUBLIC_DEMO_MODE === 'true';
