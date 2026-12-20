// Post-study control. Fan out changed indices after all current subscriptions
// have been installed. Use one bit set for each publisher. At most 96 rows.
#define EVENTS
#include "engine.cpp"
struct Set {
    uint64_t lo=0,hi=0;
    bool any() const {return lo||hi;}
    void add(int i){(i<64?lo:hi)|=1ull<<(i%64);}
    void drop(int i){(i<64?lo:hi)&=~(1ull<<(i%64));}
    void include(Set s){lo|=s.lo;hi|=s.hi;}
    int pop(){
        if(lo){
            int j=__builtin_ctzll(lo);
            lo&=lo-1;
            return j;
        }
        int j=__builtin_ctzll(hi);
        hi&=hi-1;
        return 64+j;
    }
};
template<bool all,bool audit>
State push(Net &m,int T,State* path,Cost &c){
    State x{},value{};
    Set dest[N],active,force;
    State last;
    last.fill(-1);
    for(int i=0;i<m.n;i++){
        active.add(i);
        const auto &r=m.rows[i];
        if(!r.op)continue;
        if(!r.head.dom)force.add(i);
        else dest[r.head.p].add(i);
        if constexpr(all){
            if(r.op==2)for(int d=0;d<D;d++){
                auto &e=m.get(i,d);
                if(e.dom)dest[e.p].add(i);
                else force.add(i);
            }
        }
    }
    int t=0;
    for(;t<T;t++){
        Set moved;
        while(active.any()){
            int i=active.pop();
            if constexpr(audit)c.updates++;
            auto &r=m.rows[i];
            int v=r.value;
            if(r.op)v=r.head.read(i,x);
            if(r.op==2){
                const auto &book=m.get(i,v);
                if constexpr(!all){
                    if(r.head.dom){
                        int a=r.head.p,old=last[i];
                        int b=book.dom?book.p:-1;
                        if(old!=b){
                            if(old>=0&&old!=a)dest[old].drop(i);
                            if(b>=0&&b!=a)dest[b].add(i);
                            last[i]=b;
                            if constexpr(audit)++c.replacements;
                        }
                        if(b>=0)force.drop(i);
                        else force.add(i);
                    }
                }
                v=book.read(i,x);
            }
            if(v!=x[i]){moved.add(i);value[i]=v;}
        }
        if(!moved.any())break;
        active=force;
        while(moved.any()){
            int j=moved.pop();
            x[j]=value[j];
            active.include(dest[j]);
            if constexpr(audit)++c.moves;
        }
        if constexpr(audit)if(path[t]!=x)throw runtime_error("bad push wave");
    }
    if constexpr(audit)for(;t<T;t++)if(path[t]!=x)throw runtime_error("bad push tail");
    return x;
}
// Specialize the pull loop to a fixed two-source budget. Source ids are
// stored at evaluation, and sleeping rows only probe the last change flags.
template<bool audit>
State pull(Net &m,int T,State* path,Cost &c){
    State x{},y{};
    bool delta1[N+2]={},delta2[N+2]={};
    auto was=delta1,now=delta2;
    int a[N],b[N];
    was[N]=true;now[N]=true;
    for(int i=0;i<m.n;i++)a[i]=b[i]=N;
    State *h=&x,*next=&y;
    int t=0;
    for(;t<T;t++){
        bool changed=false;
        for(int i=0;i<m.n;i++){
            int v=(*h)[i];
            if(was[a[i]]||was[b[i]]){
                bool ok;
                int j,k;
                v=m.row(i,*h,j,k,ok);
                if constexpr(audit)c.updates++;
                a[i]=(!ok||j<0)?N:j;
                b[i]=k<0?a[i]:k;
                if(j<0)a[i]=b[i]=N+1; // permanent silence for constants
            }
            now[i]=(v!=(*h)[i]);changed|=now[i];
            (*next)[i]=v;
        }
        swap(was,now);swap(h,next);
        if(!changed)break;
        if constexpr(audit)if(*h!=path[t])throw runtime_error("bad pull wave");
    }
    if constexpr(audit)for(;t<T;t++)if(*h!=path[t])throw runtime_error("bad pull tail");
    return *h;
}
const vector<string> extra={"push","pull","static","suffix","sweep","cert","ordered"};
template<bool audit>
State request(const Params& p,const Sample& s,int T,int algo,State *path,Cost &c){
    Net m(p,s.lines);
    switch(algo){
        case 0:return push<false,audit>(m,T,path,c);
        case 1:return pull<audit>(m,T,path,c);
        case 2:return push<true,audit>(m,T,path,c);
        case 3:return run<audit>(m,T,SPAN,1,c);
        case 4:return run<audit>(m,T,PASS,1,c);
        case 5:return run<audit>(m,T,CERT,1,c);
        case 6:return run<audit>(m,T,ORD,1,c);
        default:throw runtime_error("method");
    }
}
int main(int argc,char **argv){
    if(argc!=4)return 2;
    Params p(argv[1]);
    ifstream f(argv[2]);
    vector<Sample> items;
    Sample u;
    bool test=string(argv[3])=="check";
    if(test)cout<<"n,kind,id,T,method,updates,subChanges,publish\n";
    while(f>>u.n>>u.k>>u.id){
        if(u.n<5||u.n>N)throw runtime_error("length");
        u.lines.resize(u.n);
        for(auto &s:u.lines)if(!(f>>s))throw runtime_error("data");
        if(u.id<32)items.push_back(u);
        if(!test)continue;
        for(int T:{5,u.n}){
            Net m(p,u.lines);
            State ref[N]; Cost c;
            auto y=run<true>(m,T,FULL,1,c,ref);
            for(int j=0;j<3;j++){
                Cost d,e;
                if(request<true>(p,u,T,j,ref,d)!=y||request<false>(p,u,T,j,nullptr,e)!=y)
                    throw runtime_error("discrepancy");
                cout<<u.n<<','<<u.k<<','<<u.id<<','<<T<<','<<extra[j]<<','
                    <<d.updates<<','<<d.replacements<<','<<d.moves<<'\n';
            }
        }
    }
    if(items.size()!=288)return 3;
    if(test)return 0;
    mt19937 rng(6981);
    cout<<"n,T,rep,policy,requests,ns,checksum\n";
    for(int n:{24,48,96})for(int t:{5,n}){
        vector<int> order={0,1,2,3,4,5};
        if(n==t)order.push_back(6);
        uint64_t expected=0;
        for(int r=-1;r<11;r++){
            shuffle(order.begin(),order.end(),rng);
            for(int j:order){
                uint64_t checksum=0;
                auto begin=Clock::now();
                for(int k=0;k<2;k++)for(auto &s:items)if(s.n==n){
                    Cost cost;
                    checksum+=consume(request<false>(p,s,t,j,nullptr,cost),n);
                }
                auto dt=chrono::duration_cast<chrono::nanoseconds>(Clock::now()-begin).count();
                if(!expected)expected=checksum;
                if(expected!=checksum)throw runtime_error("timed result");
                cout<<n<<','<<t<<','<<r<<','<<extra[j]<<",192,"<<dt<<','<<checksum<<'\n';
            }
        }
    }
}

