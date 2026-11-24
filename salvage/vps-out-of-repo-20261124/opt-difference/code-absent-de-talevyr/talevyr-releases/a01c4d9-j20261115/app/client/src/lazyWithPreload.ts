import { lazy, type ComponentType, type LazyExoticComponent } from 'react';

type ComponentModule<T extends ComponentType<any>> = { default: T };

export type PreloadableLazyComponent<T extends ComponentType<any>> = LazyExoticComponent<T> & {
  preload: () => Promise<ComponentModule<T>>;
};

export function lazyWithPreload<T extends ComponentType<any>>(
  factory: () => Promise<ComponentModule<T>>,
): PreloadableLazyComponent<T> {
  const Component = lazy(factory) as PreloadableLazyComponent<T>;
  Component.preload = factory;
  return Component;
}
