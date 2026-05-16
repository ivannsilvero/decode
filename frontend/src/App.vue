<template>
  <div class="layout">
    <aside class="sidebar">
      <div class="sidebar-header">
        <span class="logo">decode</span>
      </div>

      <nav>
        <button
          class="nav-item"
          :class="{ active: view === 'add' }"
          @click="view = 'add'"
        >+ Add chat</button>

        <button
          class="nav-item"
          :class="{ active: view === 'multi' }"
          :disabled="chats.length < 2"
          @click="view = 'multi'"
        >Cross-chat analysis</button>

        <div class="chat-list">
          <button
            v-for="chat in chats"
            :key="chat.id"
            class="nav-item chat-item"
            :class="{ active: activeId === chat.id }"
            @click="openChat(chat.id)"
          >
            <span class="platform-dot" :class="chat.platform" />
            {{ chat.label }}
          </button>
        </div>
      </nav>
    </aside>

    <main class="content">
      <AddChat v-if="view === 'add'" @done="openChat" />
      <MultiView v-else-if="view === 'multi'" />
      <ChatView
        v-else-if="view === 'chat' && activeChat"
        :chat="activeChat"
        @delete="deleteChat"
      />
      <div v-else class="empty-state">
        <p>Add a chat to get started.</p>
      </div>
    </main>
  </div>
</template>

<script setup lang="ts">
import { ref, computed } from 'vue'
import { chats, removeChat } from './store'
import AddChat from './components/AddChat.vue'
import ChatView from './components/ChatView.vue'
import MultiView from './components/MultiView.vue'

type View = 'add' | 'chat' | 'multi'

const view = ref<View>(chats.value.length ? 'chat' : 'add')
const activeId = ref<string>(chats.value[0]?.id ?? '')

const activeChat = computed(() => chats.value.find(c => c.id === activeId.value))

function openChat(id: string) {
  activeId.value = id
  view.value = 'chat'
}

function deleteChat(id: string) {
  removeChat(id)
  if (chats.value.length) {
    openChat(chats.value[0].id)
  } else {
    view.value = 'add'
    activeId.value = ''
  }
}
</script>
