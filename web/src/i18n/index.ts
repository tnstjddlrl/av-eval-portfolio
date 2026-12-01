import { ko, type MessageKey } from './ko'

export function t(key: MessageKey): string {
  return ko[key]
}
