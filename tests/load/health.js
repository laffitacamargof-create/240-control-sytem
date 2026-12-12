import http from 'k6';
import { check, sleep } from 'k6';

export const options = {
  stages: [
    { duration: '10s', target: 10 },
    { duration: '15s', target: 30 },
    { duration: '20s', target: 60 },
    { duration: '20s', target: 100 },
    { duration: '15s', target: 0 }
  ],
  thresholds: {
    http_req_failed: ['rate<0.01'],
    http_req_duration: ['p(95)<1500'],
    checks: ['rate>0.99']
  }
};

const baseUrl = __ENV.BASE_URL || 'http://127.0.0.1:8000';

export default function () {
  const health = http.get(`${baseUrl}/api/health`, {
    headers: { 'Accept': 'application/json' },
    tags: { scenario: 'isolated-health-smoke' }
  });
  check(health, {
    'health endpoint returns 200': r => r.status === 200,
    'health payload reports ok': r => {
      try { return r.json('ok') === true; } catch (_) { return false; }
    }
  });

  // Every virtual user has a separate pre-seeded local session.
  const token = `qa-session-${__VU}`;
  const session = http.get(`${baseUrl}/api/auth/me`, {
    headers: { 'Accept': 'application/json', 'Authorization': `Bearer ${token}` },
    tags: { scenario: 'authenticated-user-session' }
  });
  check(session, {
    'authenticated session returns 200': r => r.status === 200,
    'session belongs to this virtual user': r => {
      try { return r.json('user.username') === `qa-user-${__VU}`; } catch (_) { return false; }
    }
  });

  // Authentication boundary must remain closed for anonymous clients.
  const anonymous = http.get(`${baseUrl}/api/modules`, {
    headers: { 'Accept': 'application/json' },
    responseCallback: http.expectedStatuses(401),
    tags: { scenario: 'unauthenticated-access-guard' }
  });
  check(anonymous, {
    'protected API rejects anonymous request': r => r.status === 401
  });

  sleep(0.2);
}
