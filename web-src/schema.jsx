// SPDX-License-Identifier: Apache-2.0
/**
 * Argumenty narzędzia jako formularz ze schematu (JSON Schema). Pole bez wartości nie trafia do argumentów.
 * JSON wpisuje się tylko tam, gdzie schemat nie daje prostego pola (obiekty, listy obiektów).
 */
import { ui } from "@xbpm/sdk";
import { useState } from "react";
import { useTexts } from "./texts";

const typeOf = (p) => (Array.isArray(p?.type) ? p.type.find((t) => t !== "null") : p?.type);
const PRIMITIVE = ["string", "number", "integer"];
const LONG = /(text|body|content|message|description|query|prompt|tresc|opis)/i;

export function SchemaForm({ schema, values, onChange, onInvalid }) {
  const t = useTexts();
  const properties = schema?.properties ?? {};
  const names = Object.keys(properties);
  const required = new Set(schema?.required ?? []);
  const set = (name, value) => {
    const next = { ...values };
    if (value === undefined) delete next[name];
    else next[name] = value;
    onChange(next);
  };
  if (!names.length) {
    // narzędzie bez opisanych pól: argumenty wolne albo żadne
    if (!schema?.additionalProperties) return <p className="text-sm text-muted">{t("no_arguments")}</p>;
    return <JsonField label={t("arguments")} value={values} object onChange={(v) => onChange(v ?? {})} onInvalid={(bad) => onInvalid("*", bad)} />;
  }
  return names.map((name) => (
    <Property
      key={name}
      name={name}
      property={properties[name]}
      required={required.has(name)}
      value={values[name]}
      onChange={(v) => set(name, v)}
      onInvalid={(bad) => onInvalid(name, bad)}
    />
  ));
}

function Property({ name, property, required, value, onChange, onInvalid }) {
  const t = useTexts();
  const { ChoiceField, InfoTip, InputField, Segmented, TextArea } = ui;
  const type = typeOf(property);
  const label = `${property.title || name}${required ? " *" : ""}`;
  const enumerated = property.enum ?? (property.const !== undefined ? [property.const] : null);
  let field;
  if (enumerated) {
    const choices = enumerated.map((v, i) => ({ value: String(i), label: String(v) }));
    if (!required) choices.unshift({ value: "", label: t("skip") });
    const at = enumerated.findIndex((v) => v === value);
    field = (
      <div className="space-y-1">
        <span className="block text-sm text-muted">{label}</span>
        <ChoiceField label={label} choices={choices} value={at >= 0 ? String(at) : ""} onChange={(i) => onChange(i === "" ? undefined : enumerated[Number(i)])} />
      </div>
    );
  } else if (type === "boolean") {
    field = (
      <div className="space-y-1">
        <span className="block text-sm text-muted">{label}</span>
        <Segmented
          label={label}
          value={value === true ? "yes" : value === false ? "no" : ""}
          onChange={(v) => onChange(v === "" ? undefined : v === "yes")}
          options={[{ value: "", label: t("skip") }, { value: "yes", label: t("yes") }, { value: "no", label: t("no") }]}
        />
      </div>
    );
  } else if (type === "number" || type === "integer") {
    field = <NumberField label={label} value={value} integer={type === "integer"} onChange={onChange} />;
  } else if (type === "string") {
    const text = value ?? "";
    const set = (v) => onChange(v === "" ? undefined : v);
    field = LONG.test(name) || property.format === "multiline" ? <TextArea mono label={label} value={text} onChange={set} rows={3} /> : <InputField label={label} value={text} onChange={set} />;
  } else if (type === "array" && PRIMITIVE.includes(typeOf(property.items))) {
    field = <LinesField label={`${label} (${t("one_per_line")})`} value={value} numeric={typeOf(property.items) !== "string"} onChange={onChange} />;
  } else {
    field = <JsonField label={`${label} (JSON)`} value={value} onChange={onChange} onInvalid={onInvalid} />;
  }
  return (
    <div className="flex items-start gap-1">
      <div className="min-w-0 flex-1">{field}</div>
      {property.description && <InfoTip text={String(property.description)} label={`${t("about")}: ${name}`} />}
    </div>
  );
}

function NumberField({ label, value, integer, onChange }) {
  const { InputField } = ui;
  const [text, setText] = useState(value === undefined ? "" : String(value));
  return (
    <InputField
      label={label}
      type="number"
      step={integer ? 1 : "any"}
      value={text}
      onChange={(next) => {
        setText(next);
        const n = Number(next);
        onChange(next === "" || !Number.isFinite(n) ? undefined : integer ? Math.trunc(n) : n);
      }}
    />
  );
}

function LinesField({ label, value, numeric, onChange }) {
  const { TextArea } = ui;
  const [text, setText] = useState((value ?? []).join("\n"));
  return (
    <TextArea
      label={label}
      rows={3}
      mono
      value={text}
      onChange={(next) => {
        setText(next);
        let lines = next.split("\n").map((l) => l.trim()).filter(Boolean);
        if (numeric) lines = lines.map(Number).filter(Number.isFinite);
        onChange(lines.length ? lines : undefined);
      }}
    />
  );
}

function JsonField({ label, value, object = false, onChange, onInvalid }) {
  const t = useTexts();
  const { TextArea } = ui;
  const [text, setText] = useState(value === undefined || (object && !Object.keys(value).length) ? "" : JSON.stringify(value, null, 2));
  const [error, setError] = useState(null);
  return (
    <TextArea
      label={label}
      rows={4}
      mono
      value={text}
      error={error}
      onChange={(next) => {
        setText(next);
        let parsed;
        let bad = false;
        if (next.trim()) {
          try {
            parsed = JSON.parse(next);
            bad = object && (typeof parsed !== "object" || parsed === null || Array.isArray(parsed));
          } catch {
            bad = true;
          }
        }
        setError(bad ? t("bad_json") : null);
        onInvalid(bad);
        if (!bad) onChange(parsed);
      }}
    />
  );
}
