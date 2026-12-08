import http from 'k6/http';
import { check, sleep } from 'k6';

export const options = {
  stages: [
    { duration: '10s', target: 5 },
    { duration: '15s', target: 15 },
    { duration: '15s', target: 30 },
    { duration: '10s', target: 0 }
  ],
  thresholds: {
    http_req_failed: ['rate<0.01'],
    http_req_duration: ['p(95)<1500']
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

  // Auth must remain closed while the public health probe remains available.
  const protectedResponse = http.get(`${baseUrl}/api/modules`, {
    headers: { 'Accept': 'application/json' },
    responseCallback: http.expectedStatuses(401),
    tags: { scenario: 'unauthenticated-access-guard' }
  });
  check(protectedResponse, {
    'protected API rejects anonymous request': r => r.status === 401
  });

  sleep(0.2);
}
