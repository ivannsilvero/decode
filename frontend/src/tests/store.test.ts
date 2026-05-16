import { describe, it, expect, beforeEach, vi } from 'vitest'
import { chats, addChat, removeChat } from '../store'
import type { SavedChat } from '../types'

const makeChat = (id: string, label = 'Test'): SavedChat => ({
  id,
  label,
  platform: 'instagram',
  addedAt: 1000,
  result: {} as never,
})

beforeEach(() => {
  chats.value = []
  localStorage.clear()
})

describe('addChat', () => {
  it('prepends to the list', () => {
    addChat(makeChat('a', 'First'))
    addChat(makeChat('b', 'Second'))
    expect(chats.value[0].id).toBe('b')
    expect(chats.value[1].id).toBe('a')
  })
})

describe('removeChat', () => {
  it('removes by id', () => {
    addChat(makeChat('a'))
    addChat(makeChat('b'))
    removeChat('a')
    expect(chats.value.map(c => c.id)).toEqual(['b'])
  })

  it('is a no-op for unknown id', () => {
    addChat(makeChat('a'))
    removeChat('z')
    expect(chats.value).toHaveLength(1)
  })
})

describe('localStorage persistence', () => {
  it('persists chats on change', async () => {
    addChat(makeChat('a'))
    await new Promise(r => setTimeout(r, 0)) // let watcher flush
    const stored = JSON.parse(localStorage.getItem('decode_chats') ?? '[]')
    expect(stored[0].id).toBe('a')
  })

  it('falls back to empty array on malformed storage', async () => {
    localStorage.setItem('decode_chats', 'not json {{{')
    vi.resetModules()
    const { chats: freshChats } = await import('../store')
    expect(Array.isArray(freshChats.value)).toBe(true)
    expect(freshChats.value).toHaveLength(0)
  })
})
