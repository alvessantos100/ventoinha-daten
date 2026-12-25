import { useState, useEffect } from "react"
import { createRoot } from "react-dom/client"
import {
  Wind,
  Moon,
  Check,
  RotateCcw,
  PanelTop,
  Cpu,
  Gauge,
  Info,
  LoaderCircle,
  CircleCheck,
  AlertCircle,
  X,
} from "lucide-react"
import { Badge } from "./ui/badge"
import { Button } from "./ui/button"
import { Card } from "./ui/card"
import { Switch } from "./ui/switch"

import type { LucideIcon } from "lucide-react"
import type { Command, PanelState, Mode, SwitchKey } from "./bridge"

const send = (key: Command) => window.webkit?.messageHandlers?.daten?.postMessage(key)

function Rotor({ quiet, on }: { quiet: boolean; on: boolean }) {
  return (
    <svg viewBox="0 0 200 200" className="rotor" aria-hidden="true">
      <defs>
        <radialGradient id="disk">
          <stop stopColor="#194c53" />
          <stop offset="1" stopColor="#0e1c21" />
        </radialGradient>
        <linearGradient id="blade" x1="0%" y1="0%" x2="85%" y2="100%">
          <stop stopColor="#8bf4e3" />
          <stop offset=".47" stopColor="#40dbca" />
          <stop offset="1" stopColor="#117d80" />
        </linearGradient>
        <linearGradient id="hub" x2=".4" y2="1">
          <stop stopColor="#375459" />
          <stop offset="1" stopColor="#102325" />
        </linearGradient>
      </defs>
      <circle cx="100" cy="100" r="89" fill="none" stroke="#244c50" strokeOpacity=".55" />
      {Array.from({ length: 72 }, (_, i) => (
        <path
          key={i}
          d={i % 3 ? "M100 6v5" : "M100 3v10"}
          stroke={i % 3 ? "#44817c" : "#78e9d4"}
          strokeOpacity={i % 3 ? 0.63 : 0.92}
          strokeWidth={i % 3 ? 1.3 : 1.9}
          transform={"rotate(" + i * 5 + " 100 100)"}
        />
      ))}
      <circle cx="100" cy="100" r="78" fill="url(#disk)" stroke="#28625e" />
      <circle cx="100" cy="100" r="73" fill="none" stroke="#0b1719" strokeWidth="3" />
      <g
        key={quiet ? "quiet" : "strong"}
        className={on ? "blades" : ""}
        style={{ animationDuration: quiet ? "3s" : "2.4s" }}
      >
        {Array.from({ length: 7 }, (_, i) => (
          <path
            key={i}
            transform={"rotate(" + (i * 360) / 7 + " 100 100)"}
            d="M89 86 C69 59 83 34 106 33 Q118 33 129 41 C132 45 131 48 126 50 Q99 60 104 82 Q98 87 89 86Z"
            fill="url(#blade)"
            stroke="#b2fffa"
            strokeOpacity=".33"
            strokeWidth=".8"
          />
        ))}
      </g>
      <circle cx="100" cy="100" r="18.6" fill="#081418" stroke="#488383" strokeWidth="1.2" />
      <circle cx="100" cy="100" r="13.7" fill="url(#hub)" stroke="#46666b" />
      <circle cx="100" cy="100" r="6" fill="#0f2022" stroke="#3b6967" />
    </svg>
  )
}

function App() {
  const [s, set] = useState<PanelState>(window.__initial)
  useEffect(() => {
    window.updateDaten = set
    send("ready")
    return () => {
      delete window.updateDaten
    }
  }, [])
  const selected = s.readMode || s.saved
  const quiet = selected === "silencioso"
  const busy = Boolean(s.busy)
  const choice = (name: Mode, title: string, desc: string, Icon: LucideIcon) => (
    <Button
      variant="outline"
      className="mode"
      aria-pressed={selected === name}
      onClick={() => send(name)}
      disabled={busy}
    >
      <span className="modeHead">
        <Icon size={20} />
        <strong>{title}</strong>
        <span className="check">{selected === name && <Check size={12} strokeWidth={3.3} />}</span>
      </span>
      <span className="desc">{desc}</span>
    </Button>
  )
  const option = (
    key: SwitchKey,
    value: boolean,
    title: string,
    hint: string,
    Icon: LucideIcon,
  ) => (
    <div className="setting">
      <label htmlFor={key}>
        <Icon size={18} />
        <span>
          {title}
          <small>{hint}</small>
        </span>
      </label>
      <Switch
        id={key}
        disabled={busy}
        checked={value}
        aria-label={title}
        onCheckedChange={(v) => send(`${key}${v ? "On" : "Off"}`)}
      />
    </div>
  )
  return (
    <main>
      <Card className="hero">
        <Rotor quiet={quiet} on={!!s.rpm} />
        <div className="readings">
          <div className="metric">
            <Gauge size={15} />
            Rotação <span className="time">{s.at ? "Às " + s.at : ""}</span>
          </div>
          <div className="value">
            {s.rpm != null ? s.rpm.toLocaleString("pt-BR") : "—"} <span>RPM</span>
          </div>
          <div className="line" />
          <div className="metric">
            <Cpu size={15} />
            Temperatura da CPU{" "}
            {s.temp != null && (
              <Badge className="live">
                <i />
                Ao vivo
              </Badge>
            )}
          </div>
          <div className="value">
            {s.temp ?? "—"} <span>°C</span>
          </div>
        </div>
      </Card>
      <section>
        <div className="caption">
          <h2>Modo de ventilação</h2>
          <span title="Use o atalho no teclado do notebook">
            <kbd>Fn</kbd> + <kbd>F5</kbd>
          </span>
        </div>
        <div className="modes">
          {choice("forte", "Forte", "Prioriza a refrigeração", Wind)}
          {choice("silencioso", "Silencioso", "Reduz o ruído", Moon)}
        </div>
      </section>
      <section>
        <h2>Inicialização</h2>
        <Card className="settings">
          {option(
            "remember",
            s.auto,
            "Restaurar o último modo",
            "Ao ligar o notebook ou voltar da suspensão.",
            RotateCcw,
          )}
          {option(
            "tray",
            s.tray,
            "Iniciar na barra superior",
            "Mostrar o ícone ao entrar no Xubuntu.",
            PanelTop,
          )}
        </Card>
      </section>
      <footer>
        <Info size={14} />{" "}
        {s.readMode
          ? "O modo e a rotação refletem a última leitura."
          : "Usou Fn + F5? Clique em Atualizar para conferir o modo."}
      </footer>
      {(s.message || busy) && (
        <div role="status" className={"notice " + (s.error ? "error" : "")}>
          {busy ? (
            <LoaderCircle className="spin" size={18} />
          ) : s.error ? (
            <AlertCircle size={18} />
          ) : (
            <CircleCheck size={18} />
          )}
          <span>{busy ? "Aguardando confirmação do Xubuntu…" : s.message}</span>
          {!busy && (
            <button aria-label="Dispensar" onClick={() => send("dismiss")}>
              <X size={16} />
            </button>
          )}
        </div>
      )}
    </main>
  )
}
createRoot(document.getElementById("root")!).render(<App />)
