<script setup>
import { ref } from 'vue';
import Sidebar from '../components/Sidebar.vue';
import ChatWindow from '../components/ChatWindow.vue';

const sidebarOpen = ref(true);

const toggleSidebar = () => {
  sidebarOpen.value = !sidebarOpen.value;
};

const startNewChat = () => {
  // Logic to reset chat window state
};
</script>

<template>
  <div class="flex h-screen overflow-hidden font-sans text-neutral-dark antialiased bg-neutral-light">
    <Sidebar :is-open="sidebarOpen" :history="[{ title: 'Merger Inquiry' }]" @close="sidebarOpen = false"
      @new-chat="startNewChat" />

    <ChatWindow :sidebar-open="sidebarOpen" @toggle-sidebar="toggleSidebar" />
  </div>
</template>
