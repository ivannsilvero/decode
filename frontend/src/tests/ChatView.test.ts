import { describe, it, expect } from 'vitest'
import { mount } from '@vue/test-utils'
import ChatView from '../components/ChatView.vue'
import type { SavedChat } from '../types'

const makeChat = (overrides: Partial<SavedChat['result']> = {}): SavedChat => ({
  id: 'abc',
  label: 'Ana',
  platform: 'instagram',
  addedAt: 1000,
  result: {
    platform: 'instagram',
    participants: ['Ana', 'Ben'],
    totalMessages: 20,
    imbalanceRatio: 1.5,
    perParticipant: {
      Ana: {
        messageCount: 8,
        avgWordsPerMessage: 5.2,
        questionCount: 1,
        initiations: 3,
        avgResponseTimeMinutes: 12.0,
        medianResponseTimeMinutes: 10.0,
      },
      Ben: {
        messageCount: 12,
        avgWordsPerMessage: 8.1,
        questionCount: 4,
        initiations: 7,
        avgResponseTimeMinutes: null,
        medianResponseTimeMinutes: null,
      },
    },
    logisticsDriftPoints: ['[2024-04-04 10:00] Ana: free tomorrow?'],
    toneAnalysis: {
      overallTone: 'warm',
      emotionalPolarity: 'positive',
      engagementBalance: 'one_sided_B',
      redFlags: ['Ben initiates every thread'],
      greenFlags: ['Warm tone throughout'],
      patternSummary: 'Asymmetric but warm dynamic.',
      perParticipant: {
        Ana: { tone: 'warm', investmentLevel: 'low', notableBehaviors: ['Polite but passive'] },
        Ben: { tone: 'warm', investmentLevel: 'high', notableBehaviors: ['Always initiates'] },
      },
    },
    ...overrides,
  },
})

describe('ChatView rendering', () => {
  it('renders participant names in metric cards', () => {
    const w = mount(ChatView, { props: { chat: makeChat() } })
    expect(w.text()).toContain('Ana')
    expect(w.text()).toContain('Ben')
  })

  it('renders null response times as —', () => {
    const w = mount(ChatView, { props: { chat: makeChat() } })
    // Ben has null response times
    expect(w.text()).toContain('—')
  })

  it('renders pattern summary', () => {
    const w = mount(ChatView, { props: { chat: makeChat() } })
    expect(w.text()).toContain('Asymmetric but warm dynamic.')
  })

  it('renders red and green flags', () => {
    const w = mount(ChatView, { props: { chat: makeChat() } })
    expect(w.text()).toContain('Ben initiates every thread')
    expect(w.text()).toContain('Warm tone throughout')
  })

  it('shows logistics drift section when points exist', () => {
    const w = mount(ChatView, { props: { chat: makeChat() } })
    expect(w.find('details.drift').exists()).toBe(true)
    expect(w.text()).toContain('free tomorrow?')
  })

  it('hides drift section when no points', () => {
    const w = mount(ChatView, { props: { chat: makeChat({ logisticsDriftPoints: [] }) } })
    expect(w.find('details.drift').exists()).toBe(false)
  })

  it('hides red flags section when empty', () => {
    const w = mount(ChatView, {
      props: {
        chat: makeChat({
          toneAnalysis: { ...makeChat().result.toneAnalysis, redFlags: [] },
        }),
      },
    })
    expect(w.find('.flags.red').exists()).toBe(false)
  })

  it('hides green flags section when empty', () => {
    const w = mount(ChatView, {
      props: {
        chat: makeChat({
          toneAnalysis: { ...makeChat().result.toneAnalysis, greenFlags: [] },
        }),
      },
    })
    expect(w.find('.flags.green').exists()).toBe(false)
  })

  it('emits delete with chat id', async () => {
    const w = mount(ChatView, { props: { chat: makeChat() } })
    await w.find('.delete-btn').trigger('click')
    expect(w.emitted('delete')?.[0]).toEqual(['abc'])
  })

  it('renders platform tag', () => {
    const w = mount(ChatView, { props: { chat: makeChat() } })
    expect(w.find('.platform-tag').text()).toBe('instagram')
  })
})

describe('formatBalance', () => {
  it('renders balanced', () => {
    const w = mount(ChatView, {
      props: {
        chat: makeChat({ toneAnalysis: { ...makeChat().result.toneAnalysis, engagementBalance: 'balanced' } }),
      },
    })
    expect(w.text()).toContain('Balanced')
  })

  it('renders one_sided_A', () => {
    const w = mount(ChatView, {
      props: {
        chat: makeChat({ toneAnalysis: { ...makeChat().result.toneAnalysis, engagementBalance: 'one_sided_A' } }),
      },
    })
    expect(w.text()).toContain('One-sided (A)')
  })

  it('renders one_sided_B', () => {
    const w = mount(ChatView, { props: { chat: makeChat() } })
    expect(w.text()).toContain('One-sided (B)')
  })

  it('renders unknown balance as-is', () => {
    const w = mount(ChatView, {
      props: {
        chat: makeChat({ toneAnalysis: { ...makeChat().result.toneAnalysis, engagementBalance: 'unknown_value' } }),
      },
    })
    expect(w.text()).toContain('unknown_value')
  })
})
