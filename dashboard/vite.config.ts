import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'
import { homedir } from 'os'
import { join } from 'path'

// IMPORTANT: server.fs.allow MUST include the user's ~/.ielts/ for the
// /@fs/ data loader to work. Without this, every chart shows up empty
// because Vite refuses to serve files outside the project root.
const IELTS_HOME = process.env.IELTS_HOME ?? join(homedir(), '.ielts')

export default defineConfig({
  plugins: [react()],
  server: {
    port: 5173,
    host: '127.0.0.1', // never expose this beyond localhost
    fs: {
      // Whitelist the data directory + repo root for /@fs/ access.
      allow: [IELTS_HOME, '..'],
    },
  },
  // Make the data path available to the client so dataLoader doesn't have to
  // guess. Inlined at build time as a JSON string.
  define: {
    'import.meta.env.IELTS_HOME': JSON.stringify(IELTS_HOME),
  },
})
