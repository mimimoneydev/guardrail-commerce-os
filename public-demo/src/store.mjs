import { existsSync, mkdirSync, readFileSync, renameSync, writeFileSync } from 'node:fs';
import { dirname } from 'node:path';

export class OrderStore {
  constructor(filePath = null) {
    this.filePath = filePath;
    this.orders = new Map();
    if (filePath && existsSync(filePath)) {
      try {
        const data = JSON.parse(readFileSync(filePath, 'utf8'));
        for (const [id, order] of Object.entries(data)) this.orders.set(id, order);
      } catch {
        this.orders = new Map();
      }
    }
  }

  get(id) {
    return this.orders.get(id) || null;
  }

  set(id, order) {
    this.orders.set(id, order);
    if (this.filePath) {
      mkdirSync(dirname(this.filePath), { recursive: true });
      const tmp = `${this.filePath}.tmp`;
      writeFileSync(tmp, JSON.stringify(Object.fromEntries(this.orders), null, 2));
      renameSync(tmp, this.filePath);
    }
    return order;
  }

  all() {
    return [...this.orders.values()];
  }
}
