import { fileLink } from './links';
import type { Env, Inquiry, StoredFile } from './types';

export interface Notifier {
  send(inquiry: Inquiry, files: StoredFile[]): Promise<void>;
}

export class ConsoleNotifier implements Notifier {
  async send(inquiry: Inquiry, files: StoredFile[]) {
    // Never put contact details, filenames, token values or bearer URLs in logs.
    console.info('ConsoleNotifier', inquiry.id, 'files:', files.length);
  }
}

export class GraphNotifier implements Notifier {
  constructor(private env: Env, private origin: string) {}

  async send(inquiry: Inquiry, files: StoredFile[]) {
    const lines = [
      'Inquiry ' + inquiry.id + ' at ' + inquiry.createdAt,
      'Name: ' + inquiry.name, 'Email: ' + inquiry.email,
      'Company: ' + (inquiry.company ?? '-'), 'Country: ' + (inquiry.country ?? '-'),
      'Products: ' + (inquiry.products.join(', ') || 'Not selected'),
      'Configurations: ' + (inquiry.configs ?? '-'),
      '', 'Message:', inquiry.message,
    ];
    if (files.length) {
      lines.push('', 'Private downloads (expire 7 days after issue):');
      for (const [i, file] of files.entries()) {
        const link = await fileLink(this.env.FILE_LINK_SECRET, this.origin, inquiry.id, i + 1);
        lines.push(file.name + ' (' + file.size + ' bytes)', link);
      }
    }
    await this.sendMail('New inquiry: ' + inquiry.name.replace(/[\r\n]+/g, ' '), lines, inquiry.email);
  }

  async summary(pending: number, failed: number) {
    await this.sendMail('Inquiry notifications requiring attention', [
      'Pending: ' + pending, 'Failed: ' + failed, '',
      'Run npm run inquiry:pending to list outstanding inquiry IDs.',
    ]);
  }

  private async sendMail(subject: string, lines: string[], replyTo?: string) {
    const { GRAPH_TENANT_ID, GRAPH_CLIENT_ID, GRAPH_CLIENT_SECRET, GRAPH_SENDER, INQUIRY_TO } = this.env;
    if (!GRAPH_TENANT_ID || !GRAPH_CLIENT_ID || !GRAPH_CLIENT_SECRET || !GRAPH_SENDER || !INQUIRY_TO) {
      throw new Error('Graph settings missing');
    }
    const token = await fetch('https://login.microsoftonline.com/' +
      encodeURIComponent(GRAPH_TENANT_ID) + '/oauth2/v2.0/token', {
      method: 'POST', redirect: 'manual', signal: AbortSignal.timeout(8000),
      body: new URLSearchParams({
        client_id: GRAPH_CLIENT_ID, client_secret: GRAPH_CLIENT_SECRET,
        grant_type: 'client_credentials', scope: 'https://graph.microsoft.com/.default',
      }),
    });
    if (!token.ok) throw new Error('Graph authentication failed');
    const { access_token } = await token.json<{ access_token?: string }>();
    if (!access_token) throw new Error('Graph token missing');

    const response = await fetch('https://graph.microsoft.com/v1.0/users/' +
      encodeURIComponent(GRAPH_SENDER) + '/sendMail', {
      method: 'POST', redirect: 'manual', signal: AbortSignal.timeout(8000),
      headers: { Authorization: 'Bearer ' + access_token, 'Content-Type': 'application/json' },
      body: JSON.stringify({
        message: {
          subject,
          body: { contentType: 'Text', content: lines.join('\n') },
          toRecipients: [{ emailAddress: { address: INQUIRY_TO } }],
          replyTo: replyTo ? [{ emailAddress: { address: replyTo } }] : undefined,
        },
      }),
    });
    if (!response.ok) throw new Error('Graph delivery failed');
  }
}
