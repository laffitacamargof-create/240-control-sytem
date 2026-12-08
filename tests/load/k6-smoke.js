import http from 'k6/http';
import { check, sleep } from 'k6';

const baseUrl = __ENV.BASE_URL || 'http://127.0.0.1:4173';
const targetPath = __ENV.TARGET_PATH || '/';

export const options = {
  stages: [
    { duration: '10s', target: 5 },
    { duration: '20s', target: 20 },
    { duration: '10s', target: 0 },
  ],
  thresholds: {
    http_req_failed: ['rate<0.01'],
    http_req_duration: ['p(95)<1000'],
  },
};

export default function () {
  const response = http.get(baseUrl + targetPath);
  check(response, {
    'HTTP 200': r => r.status === 200,
    'page is not empty': r => (r.body || '').length > 0,
  });
  sleep(1);
}
