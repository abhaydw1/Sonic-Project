#include<bits/stdc++.h>
using namespace std;

struct Node{
    int data;
    Node* next;
    
    Node(int x){
        data=x;
        next=NULL;
    }
};

Node* createList(vector<int>&v){
    if(v.size()==0)return NULL;
    
    Node* head=new Node(v[0]);
    Node* curr=head;
    
    for(int i=1;i<v.size();i++){
        curr->next=new Node(v[i]);
        curr=curr->next;
    }
    
    return head;
}

void print(Node* head){
    while(head){
        cout<<head->data<<" ";
        head=head->next;
    }
}

int main(){
    vector<int>v={1,2,3,4,5};
    
    Node* head=createList(v);
    
    print(head);
    
    return 0;
}