/**
 * Contract checks between the app and the API (plan m2.2.3).
 *
 * `types.gen.ts` is generated from the live OpenAPI schema. This file is the runtime
 * half: for one recorded sample response per screen group it walks the generated
 * schema and asserts the fields the API declares as required are actually there and
 * have the declared type. A backend field rename that the compiler cannot see in a
 * hand-written `any` shows up here instead of on a phone.
 *
 * Run: node src/api/contract.check.ts   (part of `npm run check:logic`)
 */
import { readdirSync, readFileSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';

import { REQUIRED_BODY_FIELDS_OF, SCHEMA_SHAPE, type SchemaName } from './types.gen.ts';

const here = dirname(fileURLToPath(import.meta.url));
const fixtureDir = join(here, 'fixtures');

type Shape = {
  $ref?: string;
  type?: string;
  enum?: unknown[];
  required?: string[];
  properties?: Record<string, Shape>;
  items?: Shape;
  anyOf?: Shape[];
  oneOf?: Shape[];
};

const failures: string[] = [];

const schemaName = (ref: string) => ref.split('/').pop() as SchemaName;

const isType = (value: unknown, type: string): boolean => {
  switch (type) {
    case 'string':
      return typeof value === 'string';
    case 'integer':
      return typeof value === 'number' && Number.isInteger(value);
    case 'number':
      return typeof value === 'number' && Number.isFinite(value);
    case 'boolean':
      return typeof value === 'boolean';
    case 'array':
      return Array.isArray(value);
    case 'object':
      return typeof value === 'object' && value !== null && !Array.isArray(value);
    case 'null':
      return value === null;
    default:
      return true;
  }
};

/** Validate one value against a schema, following refs. Appends to `failures`. */
const validate = (value: unknown, shape: Shape | undefined, where: string): void => {
  if (!shape) return;

  if (shape.$ref) {
    const name = schemaName(shape.$ref);
    const target = (SCHEMA_SHAPE as Record<string, Shape>)[name];
    if (!target) {
      failures.push(`${where}: schema ${name} is not in types.gen.ts`);
      return;
    }
    validate(value, target, where);
    return;
  }

  if (shape.anyOf || shape.oneOf) {
    const variants = shape.anyOf ?? shape.oneOf ?? [];
    if (value === null && variants.some((v) => v.type === 'null')) return;
    // A union is satisfied when at least one branch accepts the value; report only
    // when every branch fails, naming the union so the message stays readable.
    const before = failures.length;
    const accepted = variants.some((variant) => {
      const mark = failures.length;
      validate(value, variant, where);
      const ok = failures.length === mark;
      failures.length = mark;
      return ok;
    });
    if (!accepted) {
      failures.length = before;
      failures.push(`${where}: value ${JSON.stringify(value)} matches none of ${variants.length} union branches`);
    }
    return;
  }

  if (shape.type && !isType(value, shape.type)) {
    failures.push(`${where}: expected ${shape.type}, got ${typeof value}`);
    return;
  }

  if (shape.type === 'array' && Array.isArray(value)) {
    value.forEach((item, index) => {
      validate(item, shape.items, `${where}[${index}]`);
    });
    return;
  }

  if (shape.type === 'object' && value && typeof value === 'object') {
    const record = value as Record<string, unknown>;
    for (const key of shape.required ?? []) {
      if (!(key in record)) failures.push(`${where}.${key}: required field is missing`);
    }
    for (const [key, prop] of Object.entries(shape.properties ?? {})) {
      if (key in record) validate(record[key], prop, `${where}.${key}`);
    }
  }
};

const files = readdirSync(fixtureDir).filter((name) => name.endsWith('.json'));
if (files.length === 0) {
  console.error('contract.check: no fixtures — run `python -m scripts.gen_api_fixtures` in backend/');
  process.exit(1);
}

let operations = 0;
for (const file of files.sort()) {
  const fixture = JSON.parse(readFileSync(join(fixtureDir, file), 'utf8')) as {
    group: string;
    operations: Record<string, unknown>;
  };
  for (const [operation, sample] of Object.entries(fixture.operations)) {
    operations += 1;
    const schema = sample && typeof sample === 'object' && '__schema' in sample
      ? String((sample as Record<string, unknown>).__schema)
      : null;
    if (!schema) {
      failures.push(`${file} ${operation}: fixture has no __schema marker`);
      continue;
    }
    const body = (sample as Record<string, unknown>).body;
    // A bare response (`any`, `array`, ...) has no component schema to point at; the
    // generator records the JSON type instead, so validate against that directly.
    const bare = new Set(['any', 'array', 'object', 'string', 'number', 'integer', 'boolean']);
    const shape: Shape | undefined = bare.has(schema)
      ? schema === 'any' ? undefined : { type: schema }
      : { $ref: `#/components/schemas/${schema}` };
    validate(body, shape, `${fixture.group} ${operation}`);
  }
}

// The required-body table must stay reachable so the app can assert it, and it must
// name real operations from the same generated source.
if (Object.keys(REQUIRED_BODY_FIELDS_OF).length === 0) {
  failures.push('REQUIRED_BODY_FIELDS_OF is empty — the generator lost the request bodies');
}

if (failures.length > 0) {
  console.error(`contract.check: ${failures.length} failure(s) over ${operations} recorded responses`);
  for (const line of failures.slice(0, 40)) console.error(`  ${line}`);
  process.exit(1);
}

console.log(`contract.check: ${operations} recorded responses match the generated schema`);
