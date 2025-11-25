<script setup>
import { ref, inject } from 'vue';

// Get sidebar state from parent
const sidebarOpen = inject('sidebarOpen', ref(true));
const toggleSidebar = inject('toggleSidebar', () => { });

const userInput = ref('');
const chatContainer = ref(null);
const messages = ref([
  {
    role: 'assistant',
    content: "Good afternoon. I am the BCA AI Legal Assistant.",
    timestamp: new Date()
  }
]);

// Methods (sendMessage, formatTime, etc.) would go here
</script>

<template>
  <main class="flex-1 flex flex-col h-full w-full relative bg-neutral-light min-w-0">
    <!-- Header -->
    <header class="bg-white h-16 border-b border-gray-200 flex items-center justify-between px-4 shadow-sm z-10">
      <div class="flex items-center gap-3">
        <!-- Hamburger button (when sidebar is closed) -->
        <button v-if="!sidebarOpen" @click="toggleSidebar"
          class="p-2 text-primary hover:bg-gray-100 rounded-lg transition-colors" title="Open Sidebar">
          <svg xmlns="http://www.w3.org/2000/svg" class="h-6 w-6" fill="none" viewBox="0 0 24 24" stroke="currentColor">
            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M4 6h16M4 12h16M4 18h16" />
          </svg>
        </button>
        <h2 class="text-primary font-serif font-bold text-lg">Chat Assistant</h2>
      </div>
    </header>

    <!-- Chat Messages -->
    <div class="flex-1 overflow-y-auto p-4 md:p-8 space-y-6 scroll-smooth" ref="chatContainer">
      <!-- Message Loop -->
      <div v-for="(msg, idx) in messages" :key="idx"
        :class="['flex w-full fade-in-up', msg.role === 'user' ? 'justify-end' : 'justify-start']">
        <!-- Message Bubble -->
        <div
          :class="['max-w-[70%] p-4 rounded-lg shadow-sm', msg.role === 'user' ? 'bg-primary text-white rounded-br-none' : 'bg-white text-neutral-dark border border-gray-200 rounded-bl-none']">
          <p class="text-sm leading-relaxed">{{ msg.content }}</p>
        </div>
      </div>
    </div>

    <!-- Input Area -->
    <div class="bg-white border-t border-gray-200 p-4 md:p-6">
      <!-- Input Form -->
      <div class="relative">
        <input v-model="userInput" type="text" placeholder="Type your legal query..."
          class="w-full pl-4 pr-12 py-3 border border-gray-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-primary focus:border-transparent transition-shadow" />
        <button class="absolute right-2 top-1/2 -translate-y-1/2 text-primary hover:text-accent-blue p-2">
          <svg xmlns="http://www.w3.org/2000/svg" class="h-5 w-5" fill="none" viewBox="0 0 24 24" stroke="currentColor">
            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2"
              d="M12 19l9 2-9-18-9 18 9-2zm0 0v-8" />
          </svg>
        </button>
      </div>
    </div>
  </main>
</template>
