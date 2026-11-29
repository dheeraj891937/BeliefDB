(define (problem dm3)
  (:domain crane-memory)
  (:objects
    c1 - crane
    t1 - table
    a b m - block
  )
  (:init
    (handempty c1)
    (marked m)
    (ontable a t1)
    (ontable b t1)
    (ontable m t1)
    (clear a)
    (clear b)
    (clear m)
  )
  (:goal (and
    (on a b)
    (on b m)
  ))
)
