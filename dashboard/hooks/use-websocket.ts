'use client';

import { useEffect, useState, useCallback } from 'react';
import { getWebSocketClient, WebSocketMessage } from '@/lib/websocket';

export function useWebSocket() {
  const [isConnected, setIsConnected] = useState(false);
  const [lastMessage, setLastMessage] = useState<WebSocketMessage | null>(null);

  useEffect(() => {
    const client = getWebSocketClient();
    client.connect();

    const unsubscribe = client.subscribe((message) => {
      setLastMessage(message);
      if (message.type === 'connected') {
        setIsConnected(true);
      }
    });

    setIsConnected(true);

    return () => {
      unsubscribe();
    };
  }, []);

  const subscribeToTask = useCallback((taskId: string) => {
    getWebSocketClient().subscribeToTask(taskId);
  }, []);

  const subscribeToNetwork = useCallback((networkId: string) => {
    getWebSocketClient().subscribeToNetwork(networkId);
  }, []);

  return {
    isConnected,
    lastMessage,
    subscribeToTask,
    subscribeToNetwork,
  };
}




