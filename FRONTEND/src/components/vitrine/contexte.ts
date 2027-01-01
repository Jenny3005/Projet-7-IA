import { createContext, useContext } from 'react'

export const ContexteMouvement = createContext({ paused: false, toggle: () => {} })
export const useMouvement = () => useContext(ContexteMouvement)
