import { defineConfig } from 'vite';
import react from '@vitejs/plugin-react';

function manualChunks(id: string): string | undefined {
  if (!id.includes('node_modules')) {
    return undefined;
  }
  if (id.includes('@xyflow/react')) {
    return 'xyflow-vendor';
  }
  if (id.includes('lucide-react')) {
    return 'icons-vendor';
  }
  if (id.includes('react-dom') || id.includes('/react/') || id.includes('scheduler')) {
    return 'react-vendor';
  }
  return 'vendor';
}

export default defineConfig({
  plugins: [react()],
  build: {
    rollupOptions: {
      output: {
        manualChunks,
      },
    },
  },
  server: {
    host: '0.0.0.0',
    port: 5000,
    allowedHosts: true,
    proxy: {
      '/compile': 'http://localhost:8000',
      '/api': {
        target: 'http://localhost:8000',
        ws: true,
      },
    },
  },
});
