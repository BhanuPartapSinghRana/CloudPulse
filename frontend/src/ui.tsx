import { useEffect, useRef, type ReactNode } from "react";
import { ChevronDown, X } from "lucide-react";
import { pct, type Value } from "./data";

export function Brand() {
  return (
    <div className="brand">
      <img src="/pulse.svg" alt="" />
      CloudPulse
    </div>
  );
}
export function Logo({ name }: { name: string }) {
  if (name === "Azure")
    return (
      <svg aria-hidden="true" className="logo" viewBox="0 0 24 24">
        <path
          fill="#268cef"
          d="M8 2h8l7.5 20h-8l-1.8-5H9l4.5-5h2L12 4 6 22H0z"
        />
        <path fill="#4fc3ff" d="M8 2h8l7.5 20-8-7z" />
        <path fill="#1171ce" d="m8 13 10.4-.1L23.5 22h-8z" />
      </svg>
    );
  if (name === "AWS")
    return (
      <svg aria-hidden="true" className="logo aws" viewBox="0 0 40 26">
        <text
          x="1"
          y="15"
          fontSize="20"
          fontWeight="600"
          fontFamily="Arial"
          fill="currentColor"
        >
          aws
        </text>
        <path
          d="M2 18Q17 29 35 19M31 18l5-1-1 4"
          fill="none"
          stroke="#ff9b21"
          strokeWidth="2"
          strokeLinecap="round"
        />
      </svg>
    );
  return null;
}
export function ProviderLabel({ name }: { name: string }) {
  return (
    <span className="provider">
      <Logo name={name} />
      {name}
    </span>
  );
}
export function Tag({ text }: { text: string }) {
  const tone = ["Healthy", "Resolved", "In-Use", "Low", "Available"].includes(
    text,
  )
    ? "green"
    : ["Critical", "High", "Stopped", "Failed", "Deallocated"].includes(text)
      ? "red"
      : ["Medium", "Warning", "Unattached"].includes(text)
        ? "orange"
        : "blue";
  return (
    <span className={"tag " + tone}>
      <i />
      {text}
    </span>
  );
}
export function Usage({ value }: { value: Value }) {
  return (
    <div className="usage">
      {value == null ? (
        "—"
      ) : (
        <>
          <span className="track">
            <i
              style={{
                width: value + "%",
                background:
                  value >= 85
                    ? "var(--red)"
                    : value >= 70
                      ? "var(--orange)"
                      : "var(--blue)",
              }}
            />
          </span>
          {pct(value)}
        </>
      )}
    </div>
  );
}
export function Select({
  value,
  set,
  options,
  icon,
  label,
}: {
  value: string;
  set: (v: string) => void;
  options: string[];
  icon?: ReactNode;
  label: string;
}) {
  return (
    <label className="select">
      {icon}
      <span>{value}</span>
      <ChevronDown size={14} />
      <select
        aria-label={label}
        value={value}
        onChange={(e) => set(e.target.value)}
      >
        {options.map((x) => (
          <option key={x}>{x}</option>
        ))}
      </select>
    </label>
  );
}
export function Modal({
  close,
  title,
  children,
}: {
  close: () => void;
  title: string;
  children: ReactNode;
}) {
  const ref = useRef<HTMLDialogElement>(null);
  useEffect(() => {
    const el = ref.current!;
    el.showModal();
    return () => el.close();
  }, []);
  return (
    <dialog
      ref={ref}
      aria-label={title}
      onCancel={close}
      onClick={(e) => {
        if (e.target === e.currentTarget) close();
      }}
    >
      <div className="modal">
        <div className="heading">
          <h2>{title}</h2>
          <button aria-label="Close" className="icon" onClick={close}>
            <X />
          </button>
        </div>
        {children}
      </div>
    </dialog>
  );
}
export function Empty({ children }: { children: ReactNode }) {
  return <p className="empty">{children}</p>;
}
export function Detail({ items }: { items: [string, ReactNode][] }) {
  return (
    <dl>
      {items.map(([k, v]) => (
        <div key={k}>
          <dt>{k}</dt>
          <dd>{v ?? "—"}</dd>
        </div>
      ))}
    </dl>
  );
}
