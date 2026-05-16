import { ref, watch } from 'vue'
import type { SavedChat } from './types'

const STORAGE_KEY = 'decode_chats'

function load(): SavedChat[] {
  try {
    return JSON.parse(localStorage.getItem(STORAGE_KEY) ?? '[]')
  } catch {
    return []
  }
}

export const chats = ref<SavedChat[]>(load())

watch(chats, (val) => {
  localStorage.setItem(STORAGE_KEY, JSON.stringify(val))
}, { deep: true })

export function addChat(chat: SavedChat) {
  chats.value.unshift(chat)
}

export function removeChat(id: string) {
  chats.value = chats.value.filter(c => c.id !== id)
}
