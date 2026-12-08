import { plural } from './plural';
export type Topic = 'swim' | 'school';
export const order: Topic[] = ['swim', 'school'];
export const en = {
  hour: 'Wait an hour.',
  user: 'A user, an SMS, a one-off.',
  goals: 'Pick up to 3 goals. When you reach for a closed app, the app asks about one of them.',
  days: "Days nothing hit its limit. They don't have to be in a row, and none of them can be taken back.",
  group: "Closed with its group: one of them used today's limit.",
  // practices-allow copy: quoted from the vendor's own docs
  doc: 'Open an URL in the app.',
};
export const es = {
  go: 'Vamos al parque, padres e hijos, siete u ocho, agua y hielo.',
  goals: 'Elige hasta 3 metas. Cuando quieras abrir una app cerrada, la app te pregunta por una de ellas.',
};
export const forms = { one: 'one', other: 'other' };
