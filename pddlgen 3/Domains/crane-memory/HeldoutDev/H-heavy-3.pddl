(define (problem dh3)
  (:domain crane-memory)
  (:objects
    c1 c2 - crane
    t1 t2 - table
    h a b - block
  )
  (:init
    (handempty c1)
    (handempty c2)
    (heavy-capable c2)
    (heavy h)
    (ontable h t1)
    (ontable b t1)
    (clear h)
    (clear b)
    (ontable a t2)
    (clear a)
  )
  (:goal (and
    (on a h)
    (on b a)
  ))
)
