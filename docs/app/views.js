// The nine poster views (conservatory/shots.py): feet, building frame, 36 mm sensor
export const FT = .3048;
export const VIEWS = [
  { id: 1, time: 5 + 10 / 60, title: 'First light', where: 'From the lower lawn', cam: [226, -62, -.5], tgt: [0, 47, 56], lens: 31 },
  { id: 2, time: 5 + 58 / 60, title: 'Sunrise on the axis', where: 'The east front', cam: [186, 0, 4.5], tgt: [0, 0, 43], lens: 30 },
  { id: 3, time: 8 + 20 / 60, title: 'Curved glass', where: 'The south corner house', cam: [84, -322, 5], tgt: [1, -205, 25], lens: 27 },
  { id: 4, time: 10 + 20 / 60, title: 'Lotus open', where: 'North pool, looking to the dome', cam: [-91, 76, 5.4], tgt: [-30, 33, 24.5], lens: 21.5 },
  { id: 5, time: 12 + 58 / 60, title: 'Solar noon', where: 'The whole range from the air', cam: [-455, -215, 330], tgt: [-66, -4, 0], lens: 32 },
  { id: 6, time: 15.5, title: 'Under the palms', where: 'Inside the Palm Dome', cam: [13, -10, 6], tgt: [-9, 8, 40], lens: 15 },
  { id: 7, time: 18, title: 'Long light', where: 'South pool and the court range', cam: [-54, -50, 7.5], tgt: [-122, -152, 13], lens: 28 },
  { id: 8, time: 19 + 52 / 60, title: 'Last sun', where: 'The court from the west', cam: [-236, -5, 6], tgt: [0, 1, 42], lens: 32 },
  { id: 9, time: 21 + 4 / 60, title: 'Lit from within', where: 'Palm Dome over the south pool', cam: [-79, -146, 3.9], tgt: [0, -6, 15], lens: 22 }];
const box = (x0, y0, x1, y1, h) => ({ x0, y0, x1, y1, h });
const ROOMS = [1, -1].flatMap(s => [box(-14.7, 46, 14.7, 168, 24), box(-42, 184, 42, 234, 40), box(-25, 167, 25, 251, 40), box(-118, 195, -42, 222, 24), box(-167, 185, -118, 233, 34), box(-161, 90, -125, 185, 24)].map(b => s > 0 ? b : { ...b, y0: -b.y1, y1: -b.y0 }));
export const inside = (x, y, z) => { x /= FT; y /= FT; z /= FT; return (Math.hypot(x, y) < 47 && z < 60) || ROOMS.some(b => x > b.x0 && x < b.x1 && y > b.y0 && y < b.y1 && z < b.h); };
export const groundZ = x => -6 * FT * Math.min(1, Math.max(0, (x / FT - 96) / 10));
