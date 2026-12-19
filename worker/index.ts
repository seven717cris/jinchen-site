import { inquiry } from './inquiry';
import { cleanup, dailySummary, retryPending } from './scheduled';
import { download } from './links';
import type { Env } from './types';

export default {
  async fetch(request: Request, env: Env) {
    const path = new URL(request.url).pathname;
    if (path === '/api/inquiry') return inquiry(request, env);
    if (path.startsWith('/api/files/')) {
      if (request.method !== 'GET') return new Response(null, { status: 405, headers: { Allow: 'GET' } });
      try {
        return await download(request, env);
      } catch {
        return new Response(null, { status: 500, headers: { 'Cache-Control': 'no-store' } });
      }
    }
    if (path.startsWith('/api/')) return new Response(null, { status: 404 });
    return env.ASSETS.fetch(request);
  },
  async scheduled(event: ScheduledController, env: Env) {
    // Separate invocation and CPU budget from hourly cleanup and retries.
    if (event.cron === '30 0 * * *') return dailySummary(env);
    await cleanup(env.DB, event.scheduledTime);
    await retryPending(env, event.scheduledTime);
  },
} satisfies ExportedHandler<Env>;
