import React from 'react';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';

export const DashboardCard = ({ title, value, icon: Icon, description }) => (
  <Card className="border-slate-200 shadow-sm hover:shadow-md transition-shadow duration-200">
    <CardHeader className="flex flex-row items-center justify-between pb-2">
      <CardTitle className="text-sm font-medium text-slate-600">{title}</CardTitle>
      {Icon && (
        <div className="h-8 w-8 rounded-lg bg-primary-50 flex items-center justify-center">
          <Icon className="h-4 w-4 text-primary-600" />
        </div>
      )}
    </CardHeader>
    <CardContent>
      <div className="text-2xl font-bold text-slate-900">{value}</div>
      {description && <p className="text-xs text-slate-500 mt-1">{description}</p>}
    </CardContent>
  </Card>
);
