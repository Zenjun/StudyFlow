import {test,expect} from 'vitest';
test('date strings retain ISO ordering',()=>expect('2026-11-18'<'2026-11-19').toBe(true));
