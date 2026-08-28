import { clsx } from "clsx";
import { twMerge } from "tailwind-merge";
import { differenceInYears, parse } from 'date-fns';

export function cn(...inputs) {
  return twMerge(clsx(inputs));
}

export function calcularEdad(fechaNacimiento) {
  try {
    const fecha = parse(fechaNacimiento, 'yyyy-MM-dd', new Date());
    return differenceInYears(new Date(), fecha);
  } catch (error) {
    return 0;
  }
}
