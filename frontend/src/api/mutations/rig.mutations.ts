import { useMutation, useQueryClient } from '@tanstack/react-query';
import { rigKeyFactory } from '../queries/rig.queries';
import type { AxiosError } from 'axios';
import type { ApiError, UseMutationOtherOptions } from '@/lib/api-types';
import { client } from '@/lib/client';

export interface RigLedPayload {
  /** 1..N, or undefined for all LEDs. */
  index?: number;
  on: boolean;
}

const setRigLed = async ({ index, on }: RigLedPayload) => {
  await client.put(index === undefined ? '/rig/leds' : `/rig/leds/${index}`, { on });
};

export const useSetRigLed = (options?: UseMutationOtherOptions<void, AxiosError<ApiError>, RigLedPayload>) => {
  const queryClient = useQueryClient();

  return useMutation({
    ...options,
    mutationFn: setRigLed,
    onSettled: (...args) => {
      void queryClient.invalidateQueries({ queryKey: rigKeyFactory.state() });
      options?.onSettled?.(...args);
    },
  });
};

const turnRig = async (degrees: number) => {
  await client.post('/rig/turntable/turn', { degrees });
};

export const useTurnRig = (options?: UseMutationOtherOptions<void, AxiosError<ApiError>, number>) => {
  const queryClient = useQueryClient();

  return useMutation({
    ...options,
    mutationFn: turnRig,
    onSettled: (...args) => {
      void queryClient.invalidateQueries({ queryKey: rigKeyFactory.state() });
      options?.onSettled?.(...args);
    },
  });
};
