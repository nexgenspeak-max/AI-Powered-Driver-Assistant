#!/usr/bin/env node
// Create the demo trip as the dispatcher would (called by `bash run/demo.sh trip`).
// The driver app receives it as a trip offer over WebSocket and Czen reads it out.
//
// Env: DEMO_DRIVER_PHONE (default 0900000199, the account logged in on the simulator)
//      DEMO_CUSTOMER_PHONE (required; the presenter's own phone, answered live — set in run/demo.local.env)
//      DEMO_CUSTOMER_NAME  (default "Chính")
import { readFileSync } from 'node:fs';
import { createRequire } from 'node:module';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';

const repo = join(dirname(fileURLToPath(import.meta.url)), '..');
const svc = join(repo, 'src/backend/external-api-service');
const jwt = createRequire(join(svc, 'package.json'))('jsonwebtoken');

const env = Object.fromEntries(
  readFileSync(join(svc, 'envs/.env.local'), 'utf8')
    .split('\n')
    .map((l) => l.match(/^([A-Z0-9_]+)=(.*)$/))
    .filter(Boolean)
    .map((m) => [m[1], m[2].replace(/^["']|["']$/g, '')]),
);
if (!env.JWT_SECRET) throw new Error('JWT_SECRET missing in external-api-service/envs/.env.local');

// Short-lived service token, the same kind the admin panel's backend calls use (role=admin).
const token = jwt.sign({ sub: 'demo-dispatcher', role: 'admin', type: 'access' }, env.JWT_SECRET, { expiresIn: '10m' });
const base = process.env.TRIP_SERVICE_URL || 'http://127.0.0.1:8002';

const driverPhone = process.env.DEMO_DRIVER_PHONE || '0900000199';

// `node run/demo-trip.mjs where pickup|dropoff` prints "lat,lon" of the driver's newest open trip,
// so `demo.sh gps` lands inside the 200 m radius even when the trip was typed in the admin panel.
if (process.argv[2] === 'where') {
  const kind = process.argv[3] === 'dropoff' ? 'dropoff' : 'pickup';
  const r = await fetch(`${base}/api/v1/trips?driver_phone=${encodeURIComponent(driverPhone)}&limit=20`, {
    headers: { Authorization: `Bearer ${token}` },
  });
  const trips = r.ok ? await r.json() : [];
  const open = (Array.isArray(trips) ? trips : trips.items || [])
    .filter((t) => !/^(completed|cancelled|canceled|rejected|no_answer)$/i.test(t.status || ''))
    .filter((t) => t[`${kind}_lat`] != null && t[`${kind}_lng`] != null)
    .sort((a, b) => String(b.created_at).localeCompare(String(a.created_at)));
  if (!open.length) process.exit(2);
  console.log(`${open[0][`${kind}_lat`]},${open[0][`${kind}_lng`]}`);
  process.exit(0);
}

// `node run/demo-trip.mjs reset` closes the demo driver's leftover open trips (from rehearsals),
// so tomorrow's offer is the only one Czen sees. Only touches DEMO_DRIVER_PHONE's trips.
if (process.argv[2] === 'reset') {
  const r = await fetch(`${base}/api/v1/trips?driver_phone=${encodeURIComponent(driverPhone)}&limit=50`, {
    headers: { Authorization: `Bearer ${token}` },
  });
  const trips = r.ok ? await r.json() : [];
  const open = (Array.isArray(trips) ? trips : trips.items || [])
    .filter((t) => !/^(completed|cancelled|cancelled_by_driver|canceled|rejected|no_answer|no_show)$/i.test(t.status || ''));
  let closed = 0;
  for (const t of open) {
    for (const status of ['cancelled', 'completed']) {
      const p = await fetch(`${base}/api/v1/trips/${t.trip_id}`, {
        method: 'PATCH',
        headers: { 'Content-Type': 'application/json', Authorization: `Bearer ${token}` },
        body: JSON.stringify({ status }),
      });
      if (p.ok) { closed += 1; break; }
    }
  }
  console.log(`Đã đóng ${closed}/${open.length} chuyến cũ còn mở của tài xế demo`);
  process.exit(closed === open.length ? 0 : 1);
}

// `node run/demo-trip.mjs cancel` plays the customer cancelling the demo driver's newest accepted
// trip (same PATCH the customer-support voice session sends). Czen then tells the driver by voice.
if (process.argv[2] === 'cancel') {
  const r = await fetch(`${base}/api/v1/trips?driver_phone=${encodeURIComponent(driverPhone)}&limit=20`, {
    headers: { Authorization: `Bearer ${token}` },
  });
  const trips = r.ok ? await r.json() : [];
  const trip = (Array.isArray(trips) ? trips : trips.items || [])
    .filter((t) => /^(confirmed|arrived_pickup)$/i.test(t.status || ''))
    .sort((a, b) => String(b.created_at).localeCompare(String(a.created_at)))[0];
  if (!trip) {
    console.error('Không có chuyến đã nhận (confirmed / arrived_pickup) để khách hủy');
    process.exit(2);
  }
  const p = await fetch(`${base}/api/v1/trips/${trip.trip_id}`, {
    method: 'PATCH',
    headers: { 'Content-Type': 'application/json', Authorization: `Bearer ${token}` },
    body: JSON.stringify({ status: 'cancelled' }),
  });
  if (!p.ok) {
    console.error(`Hủy chuyến lỗi (HTTP ${p.status}):`, (await p.json().catch(() => ({}))).detail || '');
    process.exit(1);
  }
  console.log(`Khách ${trip.customer_name || ''} đã hủy chuyến ${trip.trip_id.slice(0, 8)} (đang ở trạng thái ${trip.status})`);
  process.exit(0);
}

const pickupTime = new Date(Date.now() + 15 * 60_000)
  .toLocaleTimeString('en-GB', { hour: '2-digit', minute: '2-digit', timeZone: 'Asia/Ho_Chi_Minh' });

if (!process.env.DEMO_CUSTOMER_PHONE) {
  console.error('Thiếu DEMO_CUSTOMER_PHONE: ghi số sẽ nghe máy vào run/demo.local.env (DEMO_CUSTOMER_PHONE=09xxxxxxxx)');
  process.exit(1);
}

const body = {
  driver_phone: driverPhone,
  customer_name: process.env.DEMO_CUSTOMER_NAME || 'Chính',
  customer_phone: process.env.DEMO_CUSTOMER_PHONE,
  pickup_address: 'Chợ Bến Thành, Lê Lợi, Quận 1, TP.HCM',
  dropoff_address: 'Nhà thờ Đức Bà, Công xã Paris, Quận 1, TP.HCM',
  pickup_lat: 10.7725, pickup_lng: 106.698,
  dropoff_lat: 10.7798, dropoff_lng: 106.699,
  pickup_time: pickupTime,
  fare: 45000,
  note: 'Khách có một vali nhỏ',
  booked_via: 'admin',
};

const res = await fetch(`${base}/api/v1/trips`, {
  method: 'POST',
  headers: { 'Content-Type': 'application/json', Authorization: `Bearer ${token}` },
  body: JSON.stringify(body),
});
const data = await res.json().catch(() => ({}));
if (!res.ok) {
  console.error(`Tạo chuyến lỗi (HTTP ${res.status}):`, data.detail || data.error || data);
  process.exit(1);
}
const masked = body.customer_phone.replace(/^(\d{4})\d+(\d{3})$/, '$1***$2');
console.log(`Đã tạo chuyến ${data.trip_id}: ${body.customer_name} (${masked}), đón ${pickupTime} tại Chợ Bến Thành → Nhà thờ Đức Bà, trạng thái ${data.status}`);
