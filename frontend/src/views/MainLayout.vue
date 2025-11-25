<script setup>
import { ref, provide } from 'vue';
import { useRoute } from 'vue-router';
import Sidebar from '../components/Sidebar.vue';

const sidebarOpen = ref(true);
const route = useRoute();

const toggleSidebar = () => {
  sidebarOpen.value = !sidebarOpen.value;
};

const closeSidebar = () => {
  sidebarOpen.value = false;
};

// Provide sidebar state to child components
provide('sidebarOpen', sidebarOpen);
provide('toggleSidebar', toggleSidebar);
</script>

<template>
  <div class="flex h-screen overflow-hidden font-sans text-neutral-dark antialiased bg-neutral-light">
    <Sidebar :is-open="sidebarOpen" :current-route="route.name" @close="closeSidebar" @toggle="toggleSidebar" />

    <div class="flex-1 flex flex-col h-full min-w-0">
      <RouterView />
    </div>
  </div>
</template>
