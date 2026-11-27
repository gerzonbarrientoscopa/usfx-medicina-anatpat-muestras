import React, { useState } from 'react';
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from '@/components/ui/table';
import { Button } from '@/components/ui/button';
import { ChevronLeft, ChevronRight } from 'lucide-react';

export const DataTable = ({ columns, data, onEdit, onDelete, onView, viewLabel="Ver", itemsPerPage = 10 }) => {
  const [currentPage, setCurrentPage] = useState(0);
  const [datosPaginados, setDatosPaginados] = useState(data);
  const [errorPaginacion, setErrorPaginacion] = useState("");

  React.useEffect(() => {
    setDatosPaginados(data);
    setCurrentPage(0);
    setErrorPaginacion("");
  }, [data]);

  const paginacion = datosPaginados?.paginacion;
  const paginaActual = paginacion?.page || currentPage + 1;
  const totalPages = paginacion?.pages || Math.ceil(data.length / itemsPerPage);
  const startIndex = currentPage * itemsPerPage;
  const endIndex = startIndex + itemsPerPage;
  const inicioDatos = paginacion ? (paginaActual - 1) * paginacion.size : startIndex;
  const finDatos = paginacion
    ? inicioDatos + datosPaginados.length
    : Math.min(endIndex, data.length);
  const currentData = paginacion ? datosPaginados : data.slice(startIndex, endIndex);

  const cambiarPagina = async (numeroPagina) => {
    const paginaDestino = Math.max(0, Math.min(numeroPagina, totalPages - 1));
    if (paginacion && datosPaginados?.cargarPagina) {
      setErrorPaginacion("");
      try {
        setDatosPaginados(await datosPaginados.cargarPagina(paginaDestino + 1));
      } catch (_error) {
        setErrorPaginacion("No se pudo cargar esta página. Intente nuevamente.");
      }
      return;
    }
    setCurrentPage(paginaDestino);
  };

  return (
    <div className="rounded-lg border border-slate-200 bg-white">
      <div className="overflow-x-auto">
        <Table>
          <TableHeader>
            <TableRow className="bg-slate-50 hover:bg-slate-50">
              {columns.map((col, idx) => (
                <TableHead key={idx} className="font-semibold text-slate-700">
                  {col.header}
                </TableHead>
              ))}
              {(onEdit || onDelete || onView) && (
                <TableHead className="font-semibold text-slate-700">Acciones</TableHead>
              )}
            </TableRow>
          </TableHeader>
          <TableBody>
            {currentData.length === 0 ? (
              <TableRow>
                <TableCell colSpan={columns.length + 1} className="text-center text-slate-500 py-8">
                  No hay datos para mostrar
                </TableCell>
              </TableRow>
            ) : (
              currentData.map((row, rowIdx) => (
                <TableRow key={rowIdx} className="hover:bg-slate-50">
                  {columns.map((col, colIdx) => (
                    <TableCell key={colIdx} className="text-sm text-slate-600">
                      {col.render ? col.render(row) : row[col.accessor]}
                    </TableCell>
                  ))}
                  {(onEdit || onDelete || onView) && (
                    <TableCell className="space-x-2">
                      {onView && (
                        <Button
                          size="sm"
                          variant="outline"
                          onClick={() => onView(row)}
                          data-testid={`view-button-${rowIdx}`}
                          className="text-sky-600 hover:bg-sky-50 border-sky-200"
                        >
                          {viewLabel}
                        </Button>
                      )}
                      {onEdit && (
                        <Button
                          size="sm"
                          variant="outline"
                          onClick={() => onEdit(row)}
                          data-testid={`edit-button-${rowIdx}`}
                          className="text-primary-600 hover:bg-primary-50 border-primary-200"
                        >
                          Editar
                        </Button>
                      )}
                      {onDelete && (
                        <Button
                          size="sm"
                          variant="outline"
                          onClick={() => onDelete(row)}
                          data-testid={`delete-button-${rowIdx}`}
                          className="text-red-600 hover:bg-red-50 border-red-200"
                        >
                          Eliminar
                        </Button>
                      )}
                    </TableCell>
                  )}
                </TableRow>
              ))
            )}
          </TableBody>
        </Table>
      </div>
      
      {totalPages > 1 && (
        <div className="flex items-center justify-between px-6 py-4 border-t border-slate-200">
          <p className="text-sm text-slate-600">
            Mostrando {inicioDatos + 1} - {finDatos} de {paginacion?.total ?? data.length}
          </p>
          <div className="flex gap-2">
            <Button
              size="sm"
              variant="outline"
              onClick={() => cambiarPagina(paginaActual - 2)}
              disabled={paginacion ? paginaActual <= 1 : currentPage === 0}
              data-testid="prev-page-button"
            >
              <ChevronLeft className="h-4 w-4" />
            </Button>
            <span className="flex items-center px-3 text-sm text-slate-600">
              Página {paginaActual} de {totalPages}
            </span>
            <Button
              size="sm"
              variant="outline"
              onClick={() => cambiarPagina(paginaActual)}
              disabled={
                paginacion
                  ? paginaActual >= totalPages
                  : currentPage >= totalPages - 1
              }
              data-testid="next-page-button"
            >
              <ChevronRight className="h-4 w-4" />
            </Button>
          </div>
        </div>
      )}
      {errorPaginacion && (
        <p role="alert" className="px-6 pb-4 text-sm text-red-600">
          {errorPaginacion}
        </p>
      )}
    </div>
  );
};
