import tailwindcss from '@tailwindcss/vite';
import react from '@vitejs/plugin-react';
import { loadEnv } from 'vite';
import { defineConfig } from 'vitest/config';

export default defineConfig(({ command, mode }) => {
  const env = loadEnv(mode, import.meta.dirname, 'VITE_');

  // Development uses the proxy. Render must build with an exact public HTTPS origin.
  if (command === 'build' && (process.env.RENDER || env.VITE_API_BASE_URL)) {
    const value = (env.VITE_API_BASE_URL ?? '').replace(/\/+$/, '');
    const url = URL.parse(value);
    if (
      !url || url.protocol !== 'https:' || url.origin !== value ||
      /^(localhost|.*\.localhost|127\..*|0\.0\.0\.0|\[::1\])$/.test(url.hostname)
    ) {
      throw new Error('Set VITE_API_BASE_URL to the public HTTPS origin without credentials or a path.');
    }
  }

  return {
    plugins: [react(), tailwindcss()],
    server: {
      port: 5173,
      proxy: {
        '/api': env.VITE_API_PROXY_TARGET || 'http://127.0.0.1:8000',
      },
      // The sample CSV is imported from the shared folder next to frontend/.
      fs: { allow: ['.', '../sample_data'] },
    },
    test: {
      environment: 'jsdom',
      setupFiles: './src/test/setup.ts',
      clearMocks: true,
      restoreMocks: true,
      unstubEnvs: true,
      unstubGlobals: true,
      // Tests must not depend on a developer's own .env file.
      env: { VITE_API_BASE_URL: '', VITE_MAX_UPLOAD_SIZE_MB: '' },
    },
  };
});
