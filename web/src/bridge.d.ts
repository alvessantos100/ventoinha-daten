export type Mode = "forte" | "silencioso"
export type SwitchKey = "remember" | "tray"
export type Command = Mode | "status" | "ready" | "dismiss" | `${SwitchKey}${"On" | "Off"}`

export interface PanelState {
  auto: boolean
  tray: boolean
  busy: boolean
  error: boolean
  message: string
  temp: number | null
  rpm: number | null
  saved: Mode | ""
  readMode: Mode | ""
  at: string
}
declare global {
  interface Window {
    __initial: PanelState
    updateDaten?: (data: PanelState) => void
    webkit?: { messageHandlers?: { daten?: { postMessage: (command: Command) => void } } }
  }
}
