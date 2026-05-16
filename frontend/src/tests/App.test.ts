import { describe, it, expect, beforeEach, vi } from 'vitest'
import { mount, flushPromises } from '@vue/test-utils'
import App from '../App.vue'
import { chats } from '../store'
import type { SavedChat } from '../types'

const makeChat = (id: string, label = 'Ana'): SavedChat => ({
  id,
  label,
  platform: 'instagram',
  addedAt: 1000,
  result: {
    platform: 'instagram',
    participants: ['Ana', 'Ben'],
    totalMessages: 5,
    imbalanceRatio: 1.0,
    perParticipant: {
      Ana: { messageCount: 3, avgWordsPerMessage: 4, questionCount: 0, initiations: 1, avgResponseTimeMinutes: null, medianResponseTimeMinutes: null },
      Ben: { messageCount: 2, avgWordsPerMessage: 5, questionCount: 1, initiations: 2, avgResponseTimeMinutes: null, medianResponseTimeMinutes: null },
    },
    logisticsDriftPoints: [],
    toneAnalysis: {
      overallTone: 'warm',
      emotionalPolarity: 'positive',
      engagementBalance: 'balanced',
      redFlags: [],
      greenFlags: [],
      patternSummary: 'All good.',
      perParticipant: {
        Ana: { tone: 'warm', investmentLevel: 'medium', notableBehaviors: [] },
        Ben: { tone: 'warm', investmentLevel: 'high', notableBehaviors: [] },
      },
    },
  },
})

beforeEach(() => {
  chats.value = []
  localStorage.clear()
  vi.restoreAllMocks()
})

describe('initial view', () => {
  it('shows AddChat when no chats saved', () => {
    const w = mount(App)
    expect(w.find('.add-chat').exists()).toBe(true)
  })

  it('shows ChatView when chats exist', () => {
    chats.value = [makeChat('a')]
    const w = mount(App)
    expect(w.find('.chat-view').exists()).toBe(true)
  })
})

describe('sidebar navigation', () => {
  it('switches to AddChat on + Add chat click', async () => {
    chats.value = [makeChat('a')]
    const w = mount(App)
    await w.findAll('.nav-item')[0].trigger('click')
    expect(w.find('.add-chat').exists()).toBe(true)
  })

  it('cross-chat button is disabled with fewer than 2 chats', () => {
    chats.value = [makeChat('a')]
    const w = mount(App)
    expect(w.findAll('.nav-item')[1].attributes('disabled')).toBeDefined()
  })

  it('cross-chat button is enabled with 2+ chats', () => {
    chats.value = [makeChat('a'), makeChat('b', 'Bob')]
    const w = mount(App)
    expect(w.findAll('.nav-item')[1].attributes('disabled')).toBeUndefined()
  })

  it('switches to MultiView on cross-chat click', async () => {
    chats.value = [makeChat('a'), makeChat('b', 'Bob')]
    const w = mount(App)
    await w.findAll('.nav-item')[1].trigger('click')
    expect(w.find('.multi-view').exists()).toBe(true)
  })

  it('switches to a specific chat via sidebar', async () => {
    chats.value = [makeChat('a', 'Ana'), makeChat('b', 'Bob')]
    const w = mount(App)
    // click second chat item (index 2 = first chat after the two nav buttons)
    await w.findAll('.nav-item')[2].trigger('click')
    expect(w.find('.chat-view').exists()).toBe(true)
  })
})

describe('platform dots', () => {
  it('renders instagram dot', () => {
    chats.value = [makeChat('a')]
    const w = mount(App)
    expect(w.find('.platform-dot.instagram').exists()).toBe(true)
  })
})

describe('AddChat done event', () => {
  it('navigates to chat view after analysis', async () => {
    chats.value = [makeChat('new-id')]

    vi.stubGlobal('fetch', vi.fn().mockResolvedValue({
      ok: true,
      json: async () => makeChat('new-id').result,
    }))
    vi.stubGlobal('crypto', { randomUUID: () => 'new-id' })

    const w = mount(App)
    // Start on add view
    await w.findAll('.nav-item')[0].trigger('click')
    expect(w.find('.add-chat').exists()).toBe(true)

    // Paste content and submit
    await w.find('textarea').setValue('{"data": true}')
    await w.find('.analyze-btn').trigger('click')
    await flushPromises()

    expect(w.find('.chat-view').exists()).toBe(true)
  })
})

describe('delete chat', () => {
  it('removes chat and shows remaining', async () => {
    chats.value = [makeChat('a', 'Ana'), makeChat('b', 'Bob')]
    const w = mount(App)

    // Open first chat and delete it
    await w.findAll('.nav-item')[2].trigger('click')
    await w.find('.delete-btn').trigger('click')

    expect(chats.value).toHaveLength(1)
    expect(w.find('.chat-view').exists()).toBe(true)
  })

  it('shows AddChat when last chat is deleted', async () => {
    chats.value = [makeChat('a')]
    const w = mount(App)
    await w.find('.delete-btn').trigger('click')

    expect(chats.value).toHaveLength(0)
    expect(w.find('.add-chat').exists()).toBe(true)
  })
})
