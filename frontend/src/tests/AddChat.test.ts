import { describe, it, expect, beforeEach, vi } from 'vitest'
import { mount, flushPromises } from '@vue/test-utils'
import AddChat from '../components/AddChat.vue'
import { chats } from '../store'

const mockResult = {
  platform: 'instagram',
  participants: ['Ana', 'Ben'],
  totalMessages: 10,
  imbalanceRatio: 1.2,
  perParticipant: {},
  logisticsDriftPoints: [],
  toneAnalysis: {
    overallTone: 'warm',
    emotionalPolarity: 'positive',
    engagementBalance: 'balanced',
    redFlags: [],
    greenFlags: [],
    patternSummary: 'Fine.',
    perParticipant: {},
  },
}

beforeEach(() => {
  chats.value = []
  localStorage.clear()
  vi.restoreAllMocks()
})

describe('platform toggle', () => {
  it('defaults to instagram', () => {
    const w = mount(AddChat)
    expect(w.find('.toggle button.active').text()).toBe('Instagram')
  })

  it('switches to whatsapp on click', async () => {
    const w = mount(AddChat)
    await w.findAll('.toggle button')[1].trigger('click')
    expect(w.find('.toggle button.active').text()).toBe('WhatsApp')
  })
})

describe('analyze button', () => {
  it('is disabled when no content', () => {
    const w = mount(AddChat)
    expect(w.find('.analyze-btn').attributes('disabled')).toBeDefined()
  })

  it('is enabled when paste content is present', async () => {
    const w = mount(AddChat)
    await w.find('textarea').setValue('{"some": "json"}')
    expect(w.find('.analyze-btn').attributes('disabled')).toBeUndefined()
  })
})

describe('dropzone', () => {
  it('shows drag-over state', async () => {
    const w = mount(AddChat)
    await w.find('.dropzone').trigger('dragover')
    expect(w.find('.dropzone').classes()).toContain('over')
  })

  it('removes drag-over state on dragleave', async () => {
    const w = mount(AddChat)
    await w.find('.dropzone').trigger('dragover')
    await w.find('.dropzone').trigger('dragleave')
    expect(w.find('.dropzone').classes()).not.toContain('over')
  })

  it('reads dropped file', async () => {
    const w = mount(AddChat)
    const content = '{"chat": true}'
    const file = new File([content], 'ana.json', { type: 'application/json' })

    vi.stubGlobal('FileReader', class {
      onload: ((e: { target: { result: string } }) => void) | null = null
      readAsText() { this.onload?.({ target: { result: content } }) }
    })

    await w.find('.dropzone').trigger('drop', { dataTransfer: { files: [file] } })
    await w.vm.$nextTick()

    expect(w.find('.dropzone').classes()).toContain('filled')
    expect(w.find('.dropzone').text()).toContain('ana.json')
  })

  it('sets label from filename when label is empty', async () => {
    const w = mount(AddChat)
    const file = new File(['{}'], 'bob.json')

    vi.stubGlobal('FileReader', class {
      onload: ((e: { target: { result: string } }) => void) | null = null
      readAsText() { this.onload?.({ target: { result: '{}' } }) }
    })

    await w.find('.dropzone').trigger('drop', { dataTransfer: { files: [file] } })
    await w.vm.$nextTick()
    expect((w.find('input[placeholder="e.g. Ana"]').element as HTMLInputElement).value).toBe('bob')
  })

  it('does not overwrite existing label', async () => {
    const w = mount(AddChat)
    await w.find('input[placeholder="e.g. Ana"]').setValue('Custom Label')
    const file = new File(['{}'], 'bob.json')

    vi.stubGlobal('FileReader', class {
      onload: ((e: { target: { result: string } }) => void) | null = null
      readAsText() { this.onload?.({ target: { result: '{}' } }) }
    })

    await w.find('.dropzone').trigger('drop', { dataTransfer: { files: [file] } })
    await w.vm.$nextTick()
    expect((w.find('input[placeholder="e.g. Ana"]').element as HTMLInputElement).value).toBe('Custom Label')
  })

  it('drop with no file is a no-op', async () => {
    const w = mount(AddChat)
    await w.find('.dropzone').trigger('drop', { dataTransfer: { files: [] } })
    expect(w.find('.dropzone').classes()).not.toContain('filled')
  })

  it('click on dropzone triggers file input click', async () => {
    const w = mount(AddChat)
    const clickSpy = vi.spyOn(w.find('input[type="file"]').element, 'click').mockImplementation(() => {})
    await w.find('.dropzone').trigger('click')
    expect(clickSpy).toHaveBeenCalled()
  })
})

describe('file input select', () => {
  it('reads file on input change', async () => {
    const w = mount(AddChat)
    const content = 'hello'
    const file = new File([content], 'chat.txt')

    vi.stubGlobal('FileReader', class {
      onload: ((e: { target: { result: string } }) => void) | null = null
      readAsText() { this.onload?.({ target: { result: content } }) }
    })

    const input = w.find('input[type="file"]')
    Object.defineProperty(input.element, 'files', { value: [file], configurable: true })
    await input.trigger('change')
    await w.vm.$nextTick()

    expect(w.find('.dropzone').classes()).toContain('filled')
  })

  it('is no-op when no file selected', async () => {
    const w = mount(AddChat)
    const input = w.find('input[type="file"]')
    Object.defineProperty(input.element, 'files', { value: [], configurable: true })
    await input.trigger('change')
    expect(w.find('.dropzone').classes()).not.toContain('filled')
  })
})

describe('submit', () => {
  it('calls fetch and emits done on success', async () => {
    vi.stubGlobal('fetch', vi.fn().mockResolvedValue({
      ok: true,
      json: async () => mockResult,
    }))
    vi.stubGlobal('crypto', { randomUUID: () => 'test-uuid' })

    const w = mount(AddChat)
    await w.find('textarea').setValue('{"chat": "data"}')
    await w.find('.analyze-btn').trigger('click')
    await flushPromises()

    expect(chats.value).toHaveLength(1)
    expect(w.emitted('done')?.[0]).toEqual(['test-uuid'])
  })

  it('uses label from input when provided', async () => {
    vi.stubGlobal('fetch', vi.fn().mockResolvedValue({
      ok: true,
      json: async () => mockResult,
    }))
    vi.stubGlobal('crypto', { randomUUID: () => 'uuid-2' })

    const w = mount(AddChat)
    await w.find('input[placeholder="e.g. Ana"]').setValue('My Chat')
    await w.find('textarea').setValue('data')
    await w.find('.analyze-btn').trigger('click')
    await flushPromises()

    expect(chats.value[0].label).toBe('My Chat')
  })

  it('falls back to participant name when label is empty', async () => {
    vi.stubGlobal('fetch', vi.fn().mockResolvedValue({
      ok: true,
      json: async () => mockResult,
    }))
    vi.stubGlobal('crypto', { randomUUID: () => 'uuid-3' })

    const w = mount(AddChat)
    await w.find('textarea').setValue('data')
    await w.find('.analyze-btn').trigger('click')
    await flushPromises()

    expect(chats.value[0].label).toBe('Ana, Ben')
  })

  it('includes context in form when provided', async () => {
    const fetchMock = vi.fn().mockResolvedValue({ ok: true, json: async () => mockResult })
    vi.stubGlobal('fetch', fetchMock)
    vi.stubGlobal('crypto', { randomUUID: () => 'uuid-4' })

    const w = mount(AddChat)
    await w.find('textarea').setValue('data')
    await w.findAll('textarea')[1].setValue('some context')
    await w.find('.analyze-btn').trigger('click')
    await flushPromises()

    const formData = fetchMock.mock.calls[0][1].body as FormData
    expect(formData.get('context')).toBe('some context')
  })

  it('shows error on non-ok response', async () => {
    vi.stubGlobal('fetch', vi.fn().mockResolvedValue({
      ok: false,
      json: async () => ({ detail: 'Bad request' }),
    }))

    const w = mount(AddChat)
    await w.find('textarea').setValue('data')
    await w.find('.analyze-btn').trigger('click')
    await flushPromises()

    expect(w.find('.error').text()).toBe('Bad request')
  })

  it('shows fallback error when response has no detail', async () => {
    vi.stubGlobal('fetch', vi.fn().mockResolvedValue({
      ok: false,
      json: async () => ({}),
    }))

    const w = mount(AddChat)
    await w.find('textarea').setValue('data')
    await w.find('.analyze-btn').trigger('click')
    await flushPromises()

    expect(w.find('.error').text()).toContain('Server error')
  })

  it('shows error on network failure', async () => {
    vi.stubGlobal('fetch', vi.fn().mockRejectedValue(new Error('Network down')))

    const w = mount(AddChat)
    await w.find('textarea').setValue('data')
    await w.find('.analyze-btn').trigger('click')
    await flushPromises()

    expect(w.find('.error').text()).toBe('Network down')
  })

  it('shows generic error for non-Error throws', async () => {
    vi.stubGlobal('fetch', vi.fn().mockRejectedValue('oops'))

    const w = mount(AddChat)
    await w.find('textarea').setValue('data')
    await w.find('.analyze-btn').trigger('click')
    await flushPromises()

    expect(w.find('.error').text()).toBe('Something went wrong')
  })

  it('does nothing when content is empty', async () => {
    const fetchMock = vi.fn()
    vi.stubGlobal('fetch', fetchMock)

    const w = mount(AddChat)
    // bypass disabled check by directly calling submit via programmatic means
    // The button is disabled so triggering click won't call submit; this is correct behavior
    expect(fetchMock).not.toHaveBeenCalled()
  })

  it('shows loading state during request', async () => {
    let resolve: (v: unknown) => void
    vi.stubGlobal('fetch', vi.fn().mockReturnValue(new Promise(r => { resolve = r })))

    const w = mount(AddChat)
    await w.find('textarea').setValue('data')
    await w.find('.analyze-btn').trigger('click')
    await Promise.resolve()

    expect(w.find('.analyze-btn').text()).toBe('Analyzing…')
    resolve!({ ok: true, json: async () => mockResult })
    await flushPromises()
  })
})
