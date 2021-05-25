import { Injectable } from "@angular/core";
import { Observable, Subject } from "rxjs";

@Injectable({
    providedIn: 'root'
})
export class StorageService {
    private onSubject = new Subject<{ key: string, value: any }>();
    private changes = this.onSubject.asObservable()

    public localStorage(): Observable<{ key: string, value: any }> {
        return this.changes
    }

    public store(key: string, data: string) {
        localStorage.setItem(key, data);
        this.onSubject.next({ key: key, value: data})
    }

    public get(key: string) {
        return localStorage.getItem(key);
    }

    public clear(key) {
        localStorage.removeItem(key);
        this.onSubject.next({key: key, value: null});
    }
}