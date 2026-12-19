<template>
  <img
    class="app-icon"
    :src="src"
    alt=""
  />
</template>

<script setup lang="ts">
import checkIcon from '@/assets/icons/check.svg';
import chevronRightIcon from '@/assets/icons/chevron-right.svg';
import closeIcon from '@/assets/icons/close.svg';
import fileXlsIcon from '@/assets/icons/file-xls.svg';
import filterIcon from '@/assets/icons/filter.svg';
import linkIcon from '@/assets/icons/link.svg';
import refreshIcon from '@/assets/icons/refresh.svg';
import searchIcon from '@/assets/icons/search.svg';
import settingsIcon from '@/assets/icons/settings.svg';
import sortingAscendingIcon from '@/assets/icons/sorting-ascending.svg';
import sortingDescendingIcon from '@/assets/icons/sorting-descending.svg';
import usersIcon from '@/assets/icons/users.svg';

const ICONS = {
  check: checkIcon,
  'chevron-right': chevronRightIcon,
  close: closeIcon,
  'file-xls': fileXlsIcon,
  filter: filterIcon,
  link: linkIcon,
  refresh: refreshIcon,
  search: searchIcon,
  settings: settingsIcon,
  'sorting-ascending': sortingAscendingIcon,
  'sorting-descending': sortingDescendingIcon,
  users: usersIcon,
} as const;

const props = defineProps<{
  name: keyof typeof ICONS;
}>();

const src = computed(() => ICONS[props.name]);
</script>

<script lang="ts">
export default {
  name: 'AppIcon',
};
</script>
