import { describe, it, expect, beforeEach, vi } from 'vitest'
import { mount, flushPromises } from '@vue/test-utils'
import MultiView from '../components/MultiView.vue'
import { chats } from '../store'
import type { SavedChat } from '../types'

const makeChat = (id: string, label: string): SavedChat => ({
  id,
  label,
  platform: 'instagram',
  addedAt: 1000,
  result: {} as never,
})

const mockMultiResult = {
  chatsAnalyzed: 2,
  recurringPatterns: ['Always initiates'],
  blindSpots: ['Chases too long'],
  whatWorks: ['Warm opener'],
  overallSummary: 'Consistent pursuer.',
  perChat: {},
}

beforeEach(() => {
  chats.value = [makeChat('a', 'Ana'), makeChat('b', 'Bob')]
  localStorage.clear()
  vi.restoreAllMocks()
})

describe('chat selector', () => {
  it('renders a checkbox for each saved chat', () => {
    const w = mount(MultiView)
    expect(w.findAll('input[type="checkbox"]')).toHaveLength(2)
    expect(w.text()).toContain('Ana')
    expect(w.text()).toContain('Bob')
  })
})

describe('analyze button', () => {
  it('is disabled when fewer than 2 chats selected', () => {
    const w = mount(MultiView)
    expect(w.find('.analyze-btn').attributes('disabled')).toBeDefined()
  })

  it('is enabled when 2 chats are selected', async () => {
    const w = mount(MultiView)
    const checkboxes = w.findAll('input[type="checkbox"]')
    await checkboxes[0].setValue(true)
    await checkboxes[1].setValue(true)
    expect(w.find('.analyze-btn').attributes('disabled')).toBeUndefined()
  })

  it('shows count in button label', async () => {
    const w = mount(MultiView)
    const checkboxes = w.findAll('input[type="checkbox"]')
    await checkboxes[0].setValue(true)
    await checkboxes[1].setValue(true)
    expect(w.find('.analyze-btn').text()).toContain('2')
  })
})

describe('submit', () => {
  it('calls fetch and renders results', async () => {
    vi.stubGlobal('fetch', vi.fn().mockResolvedValue({
      ok: true,
      json: async () => mockMultiResult,
    }))

    const w = mount(MultiView)
    const checkboxes = w.findAll('input[type="checkbox"]')
    await checkboxes[0].setValue(true)
    await checkboxes[1].setValue(true)
    await w.find('.analyze-btn').trigger('click')
    await flushPromises()

    expect(w.text()).toContain('Consistent pursuer.')
    expect(w.text()).toContain('Always initiates')
    expect(w.text()).toContain('Chases too long')
    expect(w.text()).toContain('Warm opener')
  })

  it('sends context and user when filled', async () => {
    const fetchMock = vi.fn().mockResolvedValue({ ok: true, json: async () => mockMultiResult })
    vi.stubGlobal('fetch', fetchMock)

    const w = mount(MultiView)
    const checkboxes = w.findAll('input[type="checkbox"]')
    await checkboxes[0].setValue(true)
    await checkboxes[1].setValue(true)
    await w.find('textarea').setValue('extra context')
    await w.find('.analyze-btn').trigger('click')
    await flushPromises()

    const form = fetchMock.mock.calls[0][1].body as FormData
    expect(form.get('context')).toBe('extra context')
    expect(form.get('user')).toBe('Ben')
  })

  it('does not send context when empty', async () => {
    const fetchMock = vi.fn().mockResolvedValue({ ok: true, json: async () => mockMultiResult })
    vi.stubGlobal('fetch', fetchMock)

    const w = mount(MultiView)
    const checkboxes = w.findAll('input[type="checkbox"]')
    await checkboxes[0].setValue(true)
    await checkboxes[1].setValue(true)
    await w.find('.analyze-btn').trigger('click')
    await flushPromises()

    const form = fetchMock.mock.calls[0][1].body as FormData
    expect(form.get('context')).toBeNull()
  })

  it('does not send user when empty', async () => {
    const fetchMock = vi.fn().mockResolvedValue({ ok: true, json: async () => mockMultiResult })
    vi.stubGlobal('fetch', fetchMock)

    const w = mount(MultiView)
    await w.find('input[placeholder="e.g. Ben"]').setValue('')
    const checkboxes = w.findAll('input[type="checkbox"]')
    await checkboxes[0].setValue(true)
    await checkboxes[1].setValue(true)
    await w.find('.analyze-btn').trigger('click')
    await flushPromises()

    const form = fetchMock.mock.calls[0][1].body as FormData
    expect(form.get('user')).toBeNull()
  })

  it('shows error on non-ok response with detail', async () => {
    vi.stubGlobal('fetch', vi.fn().mockResolvedValue({
      ok: false,
      json: async () => ({ detail: 'Server exploded' }),
    }))

    const w = mount(MultiView)
    const checkboxes = w.findAll('input[type="checkbox"]')
    await checkboxes[0].setValue(true)
    await checkboxes[1].setValue(true)
    await w.find('.analyze-btn').trigger('click')
    await flushPromises()

    expect(w.find('.error').text()).toBe('Server exploded')
  })

  it('shows fallback error when no detail in response', async () => {
    vi.stubGlobal('fetch', vi.fn().mockResolvedValue({
      ok: false,
      json: async () => ({}),
    }))

    const w = mount(MultiView)
    const checkboxes = w.findAll('input[type="checkbox"]')
    await checkboxes[0].setValue(true)
    await checkboxes[1].setValue(true)
    await w.find('.analyze-btn').trigger('click')
    await flushPromises()

    expect(w.find('.error').text()).toContain('Server error')
  })

  it('shows error on network failure', async () => {
    vi.stubGlobal('fetch', vi.fn().mockRejectedValue(new Error('timeout')))

    const w = mount(MultiView)
    const checkboxes = w.findAll('input[type="checkbox"]')
    await checkboxes[0].setValue(true)
    await checkboxes[1].setValue(true)
    await w.find('.analyze-btn').trigger('click')
    await flushPromises()

    expect(w.find('.error').text()).toBe('timeout')
  })

  it('shows generic error for non-Error throws', async () => {
    vi.stubGlobal('fetch', vi.fn().mockRejectedValue('boom'))

    const w = mount(MultiView)
    const checkboxes = w.findAll('input[type="checkbox"]')
    await checkboxes[0].setValue(true)
    await checkboxes[1].setValue(true)
    await w.find('.analyze-btn').trigger('click')
    await flushPromises()

    expect(w.find('.error').text()).toBe('Something went wrong')
  })

  it('shows loading state during request', async () => {
    let resolve: (v: unknown) => void
    vi.stubGlobal('fetch', vi.fn().mockReturnValue(new Promise(r => { resolve = r })))

    const w = mount(MultiView)
    const checkboxes = w.findAll('input[type="checkbox"]')
    await checkboxes[0].setValue(true)
    await checkboxes[1].setValue(true)
    await w.find('.analyze-btn').trigger('click')
    await Promise.resolve()

    expect(w.find('.analyze-btn').text()).toBe('Analyzing…')
    resolve!({ ok: true, json: async () => mockMultiResult })
    await flushPromises()
  })

  it('hides empty flag sections', async () => {
    vi.stubGlobal('fetch', vi.fn().mockResolvedValue({
      ok: true,
      json: async () => ({ ...mockMultiResult, recurringPatterns: [], blindSpots: [], whatWorks: [] }),
    }))

    const w = mount(MultiView)
    const checkboxes = w.findAll('input[type="checkbox"]')
    await checkboxes[0].setValue(true)
    await checkboxes[1].setValue(true)
    await w.find('.analyze-btn').trigger('click')
    await flushPromises()

    expect(w.find('.flags.neutral').exists()).toBe(false)
    expect(w.find('.flags.red').exists()).toBe(false)
    expect(w.find('.flags.green').exists()).toBe(false)
  })
})
